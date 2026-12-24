"""Tests for judging answers against the checked notes of the golden set."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.eval.anthropic_judge import AnthropicJudge
from src.eval.data_models import EvaluationSample, JudgeScore
from src.eval.gemini_judge import GeminiJudge
from src.eval.golden_set import load_golden_set
from src.eval.judge_retry import RetryJudgeWrapper
from src.handlers import EvaluationError, JudgeBackendError, JudgeRateLimitError, JudgeUnavailableError
from src.rag.evaluator import RAGEvaluator
from tests.test_eval_runner import FakeJudge, FakeMLflow, _row
from tests.test_eval_runner_review import _run

NOTES = "The author agrees with the judge."


class RecordingJudge(FakeJudge):
    """Keeps every prompt it is asked to score."""

    def __init__(self) -> None:
        super().__init__()
        self.prompts: list[str] = []

    def score(self, prompt: str) -> JudgeScore:
        self.prompts.append(prompt)
        return super().score(prompt)


@pytest.fixture
def judge() -> RecordingJudge:
    """Judge that records its prompts."""
    return RecordingJudge()


@pytest.fixture
def evaluator(judge: RecordingJudge) -> RAGEvaluator:
    """Evaluator with all criteria on."""
    return RAGEvaluator(config={"enabled": True}, mlflow_client=MagicMock(), judge=judge)


@pytest.mark.parametrize("criterion", ["completeness", "correctness"])
def test_notes_are_the_yardstick(evaluator: RAGEvaluator, judge: RecordingJudge, criterion: str) -> None:
    """The retrieved text is left out, or a missed passage would excuse a missing point."""
    evaluator.score_criterion(criterion, "the question", "the context", "the answer", NOTES)
    prompt = judge.prompts[0]
    assert NOTES in prompt
    assert "the question" in prompt
    assert "the answer" in prompt
    assert "the context" not in prompt


@pytest.mark.parametrize("criterion", ["faithfulness", "relevance"])
def test_other_criteria_do_not_change(evaluator: RAGEvaluator, judge: RecordingJudge, criterion: str) -> None:
    """These scores stay comparable with earlier runs."""
    evaluator.score_criterion(criterion, "the question", "the context", "the answer", NOTES)
    evaluator.score_criterion(criterion, "the question", "the context", "the answer")
    assert judge.prompts[0] == judge.prompts[1]


def test_without_notes_nothing_is_compared_with_them(evaluator: RAGEvaluator, judge: RecordingJudge) -> None:
    """Completeness falls back to the retrieved text and correctness is not scored."""
    assert evaluator.score_criterion("correctness", "q", "the context", "a", " ") is None
    evaluator.score_criterion("completeness", "q", "the context", "a")
    assert len(judge.prompts) == 1
    assert "the context" in judge.prompts[0]


def test_expected_answer_of_a_sample_is_used(evaluator: RAGEvaluator) -> None:
    """The evaluator's own batch run has the same scores."""
    with_notes = evaluator.evaluate(EvaluationSample(query="q", expected_answer=NOTES, generated_answer="a"))
    without = evaluator.evaluate(EvaluationSample(query="q", generated_answer="a"))
    assert with_notes.correctness is not None
    assert without.correctness is None
    assert evaluator._compute_aggregates([with_notes, without])["mean_correctness"] == 4.0


def test_runner_scores_saves_and_logs_correctness(tmp_path: Path, judge: RecordingJudge) -> None:
    """Every judged question is compared with its notes."""
    mlflow = FakeMLflow()
    payload = _run(tmp_path, judge=judge, mlflow_factory=lambda cfg: mlflow)
    block = payload["configs"][0]
    assert block["questions"][0]["judge"]["correctness"]["score"] == 4.0
    assert block["questions"][2]["judge"] == {}
    assert block["aggregates"]["overall"]["n_correctness"] == 2
    assert mlflow.metrics[0]["overall_mean_correctness"] == 4.0
    assert payload["judge"]["uses_notes"] is True
    assert mlflow.params[0]["judge_uses_notes"] is True


def test_results_file_has_the_retrieved_text(tmp_path: Path) -> None:
    """A failure can be explained without repeating the retrieval, also for refusals."""
    payload = _run(tmp_path)
    saved = json.loads(Path(payload["output_path"]).read_text(encoding="utf-8"))
    for index in (0, 2):
        assert [item["text"] for item in saved["configs"][0]["questions"][index]["retrieved"]] == ["context"] * 3


def test_row_without_notes_stops_the_run(tmp_path: Path) -> None:
    """Otherwise the judge would compare with nothing."""
    path = tmp_path / "golden.jsonl"
    rows = [_row("1", "analytical"), {**_row("2", "analytical"), "expected_answer_notes": " "}]
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(EvaluationError, match=":2.*expected_answer_notes"):
        load_golden_set(path)


def _failing(backend: str, status: int) -> GeminiJudge | AnthropicJudge:
    """Judge whose service answers with an HTTP error."""
    error = RuntimeError("busy")
    client = MagicMock()
    if backend == "gemini":
        error.code = status
        client.models.generate_content.side_effect = error
        judge = GeminiJudge(config={"model": "m"})
    else:
        error.status_code = status
        client.messages.create.side_effect = error
        judge = AnthropicJudge(config={"model": "m"})
    judge._client = client
    return judge


@pytest.mark.parametrize(
    ("backend", "status", "expected"),
    [
        ("gemini", 429, JudgeRateLimitError),
        ("gemini", 503, JudgeUnavailableError),
        ("gemini", 500, JudgeBackendError),
        ("anthropic", 429, JudgeRateLimitError),
        ("anthropic", 503, JudgeUnavailableError),
        ("anthropic", 529, JudgeUnavailableError),
        ("anthropic", 401, JudgeBackendError),
    ],
)
def test_http_errors_by_kind(monkeypatch: pytest.MonkeyPatch, backend: str, status: int, expected: type) -> None:
    """Only a busy service is worth another try."""
    monkeypatch.setitem(sys.modules, "google.genai", MagicMock())
    with pytest.raises(JudgeBackendError) as caught:
        _failing(backend, status).score("prompt")
    assert type(caught.value) is expected


def test_busy_service_is_tried_again() -> None:
    """A 503 is retried like a 429."""
    judge = MagicMock()
    judge.score.side_effect = [JudgeUnavailableError("gemini", "503"), JudgeScore(5.0, "ok", "5 - ok")]
    assert RetryJudgeWrapper(judge, max_attempts=3, sleep=lambda _delay: None).score("prompt").score == 5.0
    assert judge.score.call_count == 2
