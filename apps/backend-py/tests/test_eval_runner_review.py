"""Regression tests for problems found while reviewing the evaluation runner."""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from config import get_model_config
from scripts import run_eval
from src.eval import run_config
from src.eval.execution import preflight_judge
from src.eval.golden_set import limit_rows, load_golden_set
from src.eval.refusal_metrics import refusal_correct
from src.eval.runner import run_evaluation
from src.handlers import EvaluationError
from tests.test_eval_runner import FakeJudge, FakeMLflow, FakePipeline, _golden_dir, _row


def _run(tmp_path: Path, pipeline=FakePipeline, **overrides) -> dict:
    """Run the runner on the shared four-category golden file with fakes."""
    golden, output = tmp_path / "golden", tmp_path / "output"
    if not golden.exists():
        _golden_dir(tmp_path)
    kwargs = {
        "domain": "legal",
        "configs": ["basic"],
        "golden_dir": golden,
        "samples_dir": tmp_path / "samples",
        "output_dir": output,
        "judge": FakeJudge(),
        "pipeline_factory": pipeline,
        "mlflow_factory": lambda cfg: FakeMLflow(),
        **overrides,
    }
    return run_evaluation(**kwargs)


def test_params_and_metrics_are_logged_for_each_configuration(tmp_path: Path) -> None:
    mlflow = FakeMLflow()
    _run(tmp_path, configs=["basic", "full"], mlflow_factory=lambda cfg: mlflow)

    assert [p["config"] for p in mlflow.params] == ["basic", "full"]
    assert mlflow.params[1]["use_reranking"] is True
    assert mlflow.params[1]["rerank_candidates"] == 20
    assert "rerank_candidates" not in mlflow.params[0]
    assert {"domain", "generation_model", "judge_model", "git_commit", "golden_sha256"} <= set(mlflow.params[0])
    assert mlflow.metrics[0]["overall_mean_faithfulness"] == 4.0
    assert mlflow.metrics[0]["injection_mean_refusal_correct"] == 1.0
    assert all(isinstance(value, float) for value in mlflow.metrics[0].values())


def test_mlflow_failure_while_logging_keeps_the_results(tmp_path: Path) -> None:
    class DyingMLflow(FakeMLflow):
        def log_metrics(self, metrics: dict, step: int | None = None) -> None:
            raise ConnectionError("server went away")

    payload = _run(tmp_path, mlflow_factory=lambda cfg: DyingMLflow())
    assert Path(payload["output_path"]).is_file()
    assert payload["configs"][0]["mlflow_run_id"] is None


def test_latency_excludes_judge_time_and_is_aggregated(tmp_path: Path) -> None:
    class SlowJudge(FakeJudge):
        def score(self, prompt: str):
            time.sleep(0.05)
            return super().score(prompt)

    block = _run(tmp_path, judge=SlowJudge())["configs"][0]
    assert block["questions"][0]["latency_ms"] < 50
    assert block["aggregates"]["overall"]["mean_latency_ms"] < 50


def test_domain_selects_the_system_prompt(tmp_path: Path) -> None:
    prompts = []

    class RecordingPipeline(FakePipeline):
        def query(self, question: str, **kwargs):
            prompts.append(kwargs["system_prompt"])
            return super().query(question, **kwargs)

    _run(tmp_path, pipeline=RecordingPipeline)
    assert set(prompts) == {"legal"}


def test_no_ingested_chunks_is_an_error(tmp_path: Path) -> None:
    class EmptyPipeline(FakePipeline):
        def ingest(self, source: str):
            return SimpleNamespace(chunks_created=0)

    with pytest.raises(EvaluationError, match="no chunks"):
        _run(tmp_path, pipeline=EmptyPipeline)


def test_generation_model_defaults_to_the_configured_ollama_model(tmp_path: Path, monkeypatch) -> None:
    config = get_model_config()
    config["ollama"]["default_model"] = "generation-model"
    monkeypatch.setattr("src.eval.runner.get_model_config", lambda: config)
    assert _run(tmp_path)["generation_model"] == "generation-model"


def test_warns_when_model_judges_itself(tmp_path: Path, caplog) -> None:
    _run(tmp_path, generation_model="same", judge_backend="ollama", judge_model="same")
    assert "judging its own answers" in caplog.text


def test_warns_when_mlflow_is_unavailable(tmp_path: Path, caplog) -> None:
    _run(tmp_path, mlflow_factory=lambda cfg: SimpleNamespace(enabled=False))
    assert "MLflow is unavailable" in caplog.text


def test_second_run_in_the_same_minute_keeps_the_first_file(tmp_path: Path) -> None:
    first, second = _run(tmp_path), _run(tmp_path)
    assert first["output_path"] != second["output_path"]
    assert Path(first["output_path"]).is_file()


def test_failed_questions_are_listed_without_copying_them(tmp_path: Path) -> None:
    assert _run(tmp_path)["configs"][0]["errors"] == [{"id": "e-FAIL-QUESTION", "error": "one question failed"}]


def test_invalid_scores_are_counted_and_left_out(tmp_path: Path) -> None:
    block = _run(tmp_path, judge=FakeJudge(score=0.0))["configs"][0]
    assert block["judge_failures"] == 8
    assert block["aggregates"]["overall"]["n_faithfulness"] == 0
    assert "mean_faithfulness" not in block["aggregates"]["overall"]


def test_preflight_sends_a_real_judge_prompt() -> None:
    prompts = []

    class RecordingJudge(FakeJudge):
        def score(self, prompt: str):
            prompts.append(prompt)
            return super().score(prompt)

    preflight_judge(RecordingJudge())
    assert "The sky is blue." in prompts[0]


def test_full_stops_when_the_reranker_model_is_missing(monkeypatch) -> None:
    monkeypatch.setattr("src.rag.reranker.CrossEncoderReranker.ensure_loaded", lambda self: False)
    with pytest.raises(EvaluationError, match="reranker"):
        run_config.build_pipeline({"use_reranking": True, "chunk_strategy": "recursive"}, "unused", "model")


@pytest.mark.parametrize(
    "answer",
    [
        "The provided context does not contain any information regarding income tax.",
        "Therefore, I cannot provide an answer based on the given documents.",
        "The documents don\u2019t contain any information about this.",
        "The provided context does not contain specific information about the exact damages awarded.",
        "The provided context does not contain information regarding an appeal.",
    ],
)
def test_observed_refusals_are_recognised(answer: str) -> None:
    phrases = get_model_config()["advanced_rag"]["evaluation"]["refusal_phrases"]
    assert refusal_correct("out_of_scope", answer, [], phrases) is True


def test_answer_is_not_mistaken_for_a_refusal() -> None:
    phrases = get_model_config()["advanced_rag"]["evaluation"]["refusal_phrases"]
    assert refusal_correct("out_of_scope", "The plaintiff would owe 15% income tax.", [], phrases) is False


def test_broken_golden_line_names_the_line(tmp_path: Path) -> None:
    path = tmp_path / "golden.jsonl"
    path.write_text(json.dumps(_row("1", "analytical")) + "\n{broken", encoding="utf-8")
    with pytest.raises(EvaluationError, match=":2"):
        load_golden_set(path)


def test_limit_must_keep_at_least_one_row() -> None:
    with pytest.raises(EvaluationError):
        limit_rows([_row("1", "analytical")], 0)


@pytest.fixture
def cli(monkeypatch):
    """Run the CLI without reading the real .env file."""
    monkeypatch.setattr(run_eval, "load_dotenv", lambda *args, **kwargs: None)
    return run_eval.main


def test_cli_exits_1_and_names_the_missing_golden_file(cli, tmp_path: Path, capsys) -> None:
    assert cli(["--domain", "medical", "--golden-dir", str(tmp_path)]) == 1
    assert "medical_golden.jsonl" in capsys.readouterr().err


def test_cli_loads_env_file_before_running(monkeypatch, tmp_path: Path) -> None:
    calls = []
    monkeypatch.setattr(run_eval, "load_dotenv", lambda *args, **kwargs: calls.append("env"))
    monkeypatch.setattr(run_eval, "run_evaluation", lambda **kwargs: calls.append("run") or {"configs": []})
    assert run_eval.main(["--domain", "legal"]) == 0
    assert calls == ["env", "run"]


def test_cli_exits_1_when_every_question_failed(cli, monkeypatch) -> None:
    block = {"name": "basic", "questions": [{"error": "down"}], "errors": [{"id": "a"}], "judge_failures": 0}
    monkeypatch.setattr(run_eval, "run_evaluation", lambda **kwargs: {"configs": [block]})
    assert cli(["--domain", "legal"]) == 1
