"""Tests for the per-call results of streamed RAG answers."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.app.streamlit_app import validation_notice
from src.rag.answer_stream import AnswerStream
from src.rag.chunker import Chunk
from src.rag.output_validator import OutputValidationResult
from src.rag.pipeline import RAGPipeline
from src.rag.retriever import RetrievalResult

APP_PATH = Path(__file__).resolve().parents[1] / "src/app/streamlit_app.py"
TOKENS = ["one ", "two ", "three"]


def _result(page: int) -> RetrievalResult:
    """Build a retrieved chunk from the given page."""
    chunk = Chunk(
        content=f"context {page}",
        document_id=f"doc-{page}",
        chunk_id=f"chunk-{page}",
        chunk_index=0,
        metadata={"source": f"doc-{page}.pdf", "page": page},
    )
    return RetrievalResult(chunk=chunk, score=0.9)


class FakeLLM(MagicMock):
    """LLM fake that records whether its token generator was closed."""

    model_name = "fake"
    closed = False

    def generate(self, *args: object, **kwargs: object) -> str:
        return "".join(TOKENS)

    def generate_stream(self, *args: object, **kwargs: object) -> Generator[str, None, None]:
        try:
            yield from TOKENS
        finally:
            self.closed = True

    def count_tokens(self, text: str) -> int:
        return len(text.split())


@pytest.fixture
def mlflow_run() -> MagicMock:
    """MLflow run context that does not swallow exceptions."""
    run = MagicMock()
    run.__exit__.return_value = False
    return run


@pytest.fixture
def pipeline(mlflow_run: MagicMock) -> Generator[RAGPipeline, None, None]:
    """Pipeline whose retrieval returns page 1, or page 2 for questions naming 'second'."""
    mlflow = MagicMock()
    mlflow.start_run.return_value = mlflow_run
    rag = RAGPipeline(llm_client=FakeLLM(), embedding_client=MagicMock(), vectorstore=MagicMock(), mlflow_client=mlflow)
    with patch.object(
        rag._retriever,
        "retrieve_with_threshold",
        side_effect=lambda query, **_: [_result(2 if "second" in query else 1)],
    ):
        yield rag


def _pages(sources: list[RetrievalResult]) -> list[int]:
    """Return the page of each source."""
    return [source.chunk.metadata["page"] for source in sources]


def test_nothing_runs_until_the_first_token_is_read(pipeline: RAGPipeline) -> None:
    stream = pipeline.query_stream("question")

    pipeline._retriever.retrieve_with_threshold.assert_not_called()
    pipeline._mlflow.start_run.assert_not_called()
    assert (stream.sources, stream.refusal, stream.validation_passed, stream.latency_ms) == ([], None, None, None)


def test_sources_are_known_at_the_first_token_but_validation_is_not(pipeline: RAGPipeline) -> None:
    stream = pipeline.query_stream("one")

    assert next(stream) == TOKENS[0]

    assert _pages(stream.sources) == [1]
    assert stream.validation_passed is None
    assert stream.latency_ms is None
    list(stream)
    assert stream.validation_passed is True
    assert stream.latency_ms is not None


def test_interleaved_streams_keep_their_own_results(pipeline: RAGPipeline) -> None:
    def validate(answer: str, question: str, context: str) -> OutputValidationResult:
        passed = "second" not in question
        return OutputValidationResult(passed=passed, warnings=[] if passed else ["flagged"])

    with patch.object(pipeline._output_validator, "validate_response", side_effect=validate):
        first, second = pipeline.query_stream("first"), pipeline.query_stream("second")
        next(first)
        next(second)
        list(second)
        assert first.validation_passed is None
        list(first)

    assert (_pages(first.sources), first.validation_passed, first.validation_warnings) == ([1], True, [])
    assert (_pages(second.sources), second.validation_passed, second.validation_warnings) == ([2], False, ["flagged"])


def test_early_close_stops_the_model_and_ends_the_run(pipeline: RAGPipeline, mlflow_run: MagicMock) -> None:
    stream = pipeline.query_stream("question")
    next(stream)
    mlflow_run.__exit__.assert_not_called()

    stream.close()
    stream.close()

    assert pipeline._llm.closed is True
    mlflow_run.__exit__.assert_called_once()
    assert stream.validation_passed is None
    assert list(stream) == []


def test_closing_an_unread_stream_does_no_work(pipeline: RAGPipeline) -> None:
    stream = pipeline.query_stream("question")

    stream.close()

    assert list(stream) == []
    pipeline._mlflow.start_run.assert_not_called()


def test_model_failure_leaves_validation_unknown(pipeline: RAGPipeline, mlflow_run: MagicMock) -> None:
    def fail(*args: object, **kwargs: object) -> Generator[str, None, None]:
        yield "partial"
        raise ConnectionError("model stopped")

    pipeline._llm.generate_stream = fail
    stream = pipeline.query_stream("question")

    with pytest.raises(ConnectionError):
        list(stream)

    assert stream.validation_passed is None
    mlflow_run.__exit__.assert_called_once()


@pytest.mark.parametrize("passed", [True, False])
def test_full_stream_matches_query(pipeline: RAGPipeline, passed: bool) -> None:
    check = OutputValidationResult(passed=passed, warnings=[] if passed else ["flagged"])
    with patch.object(pipeline._output_validator, "validate_response", return_value=check):
        response = pipeline.query("question")
        stream = pipeline.query_stream("question")
        text = "".join(stream)

    assert text == response.answer
    assert _pages(stream.sources) == _pages(response.sources) == [1]
    assert stream.validation_passed is response.validation_passed is passed
    assert stream.validation_warnings == response.validation_warnings


def test_low_confidence_refusal_matches_query(pipeline: RAGPipeline) -> None:
    with patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[]):
        response = pipeline.query("question")
        stream = pipeline.query_stream("question")
        text = "".join(stream)

    assert text == response.answer
    assert (stream.refusal, stream.sources) == ("low_confidence", [])
    assert stream.validation_passed is response.validation_passed is True


def test_returned_lists_are_copies(pipeline: RAGPipeline) -> None:
    check = OutputValidationResult(passed=False, warnings=["flagged"])
    with patch.object(pipeline._output_validator, "validate_response", return_value=check):
        stream = pipeline.query_stream("question")
        list(stream)

    stream.sources.clear()
    stream.validation_warnings.clear()

    assert len(stream.sources) == 1
    assert stream.validation_warnings == ["flagged"]


@pytest.mark.parametrize(
    ("passed", "warnings", "expected"),
    [
        (True, [], None),
        (False, ["flagged"], "Output validation flags: flagged"),
        (False, [], "Output validation flags: no details given"),
        (None, [], "The final safety check did not run on this answer."),
    ],
)
def test_validation_notice(passed: bool | None, warnings: list[str], expected: str | None) -> None:
    assert validation_notice(passed, warnings) == expected


@pytest.mark.parametrize(
    ("passed", "expected"),
    [(True, []), (False, ["Output validation flags: flagged"]), (None, [validation_notice(None, [])])],
)
def test_streamlit_page_shows_answer_sources_and_warning(passed: bool | None, expected: list[str]) -> None:
    from streamlit.testing.v1 import AppTest

    def start(stream: AnswerStream) -> Generator[str, None, None]:
        stream.set_sources([_result(7)])
        yield "The answer."
        if passed is not None:
            stream.set_validation(passed, [] if passed else ["flagged"])

    rag = MagicMock()
    rag.query_stream.side_effect = lambda *args, **kwargs: AnswerStream(start)
    with patch("src.app.state.get_pipeline", return_value=rag):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        before = len(app.main.warning)
        app.chat_input[0].set_value("Question?").run()

    assert not app.exception
    assert any("The answer." in item.value for item in app.markdown)
    assert any("doc-7.pdf" in item.value and "p. 7" in item.value for item in app.markdown)
    assert [item.value for item in app.main.warning][before:] == expected
