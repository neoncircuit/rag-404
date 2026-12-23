"""Tests that a refused question does not affect the questions after it."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.rag.pipeline import RAGPipeline
from src.rag.refusal import LOW_CONFIDENCE_REFUSAL, without_refusals
from src.rag.vectorstore import ChromaVectorStore

COURT = [{"role": "user", "content": "What did the court decide?"}, {"role": "assistant", "content": "It allowed it."}]
REFUSED = [
    {"role": "user", "content": "How hot is tungsten?"},
    {"role": "assistant", "content": LOW_CONFIDENCE_REFUSAL},
]
WHY = [{"role": "user", "content": "Why?"}, {"role": "assistant", "content": "Because of the evidence."}]
CURRENT = [{"role": "user", "content": "Who appealed?"}]


@pytest.mark.parametrize(
    ("history", "expected"),
    [
        (None, []),
        ([], []),
        (COURT + WHY, COURT + WHY),
        (COURT + REFUSED + WHY, COURT + WHY),
        (REFUSED + REFUSED, []),
        # A caller may also send the current question
        (COURT + REFUSED + CURRENT, COURT + CURRENT),
        (REFUSED[1:] + COURT, COURT),
    ],
)
def test_only_refused_turns_are_dropped(history: list[dict] | None, expected: list[dict]) -> None:
    """Other turns keep their order, and the caller's list is not changed."""
    before = list(history or [])
    assert without_refusals(history) == expected
    assert (history or []) == before


@pytest.fixture
def llm() -> MagicMock:
    """Model that always writes the same text."""
    model = MagicMock(model_name="fake")
    model.generate.return_value = "Who appealed the case?"
    model.generate_stream.side_effect = lambda *args, **kwargs: iter(["The plaintiff."])
    model.count_tokens.return_value = 1
    return model


@pytest.fixture
def pipeline(llm: MagicMock, tmp_path: Path) -> RAGPipeline:
    """Pipeline with one document that matches every question."""
    embedding = MagicMock(model_name="fake")
    embedding.embed_documents.side_effect = lambda texts, **kwargs: [[1.0, 0.0]] * len(texts)
    embedding.embed_query.return_value = [1.0, 0.0]
    document = tmp_path / "case.txt"
    document.write_text("The plaintiff appealed to the High Court.", encoding="utf-8")
    built = RAGPipeline(llm, embedding, ChromaVectorStore(persist_directory=str(tmp_path / "chroma")))
    built.ingest(str(document))
    llm.reset_mock()
    return built


def _ask(pipeline: RAGPipeline, path: str, history: list[dict]) -> str:
    """Ask on one of the two paths and return the answer."""
    if path == "query":
        return pipeline.query("Who appealed?", history=history).answer
    return "".join(pipeline.query_stream("Who appealed?", history=history))


@pytest.mark.parametrize("path", ["query", "query_stream"])
def test_model_never_sees_the_refused_turn(pipeline: RAGPipeline, llm: MagicMock, path: str) -> None:
    """Neither the search question nor the answer is based on it."""
    assert _ask(pipeline, path, COURT + REFUSED) != LOW_CONFIDENCE_REFUSAL
    prompts = [str(call) for call in llm.generate.call_args_list + llm.generate_stream.call_args_list]
    assert len(prompts) == 2
    for prompt in prompts:
        assert "What did the court decide?" in prompt
        assert "tungsten" not in prompt
        assert "enough confidence" not in prompt


@pytest.mark.parametrize("path", ["query", "query_stream"])
def test_question_is_searched_as_typed_when_all_earlier_ones_were_refused(pipeline: RAGPipeline, path: str) -> None:
    """Nothing is left to rewrite it with."""
    _ask(pipeline, path, REFUSED)
    pipeline._embedding.embed_query.assert_called_with("Who appealed?")
