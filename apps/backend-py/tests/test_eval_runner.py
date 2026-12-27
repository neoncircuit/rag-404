"""Unit tests for the unified evaluation runner."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.eval.golden_set import limit_rows, load_golden_set
from src.eval.page_metrics import page_key
from src.eval.reporter import aggregate_questions
from src.eval.runner import run_evaluation
from src.handlers import EvaluationError


def _row(row_id: str, category: str, relevant: list[dict] | None = None) -> dict:
    return {
        "id": row_id,
        "query": f"query {row_id}",
        "category": category,
        "expected_answer_notes": "notes",
        "relevant": relevant or [],
        "verified_by": "James",
    }


def test_golden_load_limit_and_missing(tmp_path: Path) -> None:
    path = tmp_path / "golden.jsonl"
    path.write_text(
        "\n".join(
            json.dumps(r)
            for r in [
                _row("1", "factoid_exact", [{"source": "x.pdf", "page": 1, "quote": "q"}]),
                _row("2", "factoid_exact"),
            ]
        ),
        encoding="utf-8",
    )
    rows = load_golden_set(path)
    assert len(rows) == 2
    assert len(limit_rows(rows, 1)) == 1

    with pytest.raises(EvaluationError):
        load_golden_set(tmp_path / "missing.jsonl")


def test_page_key_and_repeated_pages() -> None:
    key = page_key("/tmp/1487.pdf", 3)
    assert key == "1487.pdf#3"


def test_aggregate_ignores_missing_retrieval_and_judge() -> None:
    questions = [
        {"category": "factoid_exact", "retrieval": {"ndcg_at_k": 1.0}, "judge": {"faithfulness": {"score": 4.0}}},
        {"category": "factoid_exact", "retrieval": None, "judge": {"faithfulness": {"score": None, "error": "bad"}}},
        {"category": "out_of_scope", "retrieval": None, "judge": {}},
    ]
    aggregates = aggregate_questions(questions)
    assert aggregates["overall"]["n"] == 3
    assert aggregates["overall"]["mean_ndcg_at_k"] == 1.0
    assert aggregates["overall"]["n_ndcg_at_k"] == 1
    assert aggregates["overall"]["mean_faithfulness"] == 4.0
    assert aggregates["overall"]["n_faithfulness"] == 1


def test_runner_exit_missing_golden(tmp_path: Path) -> None:
    with pytest.raises(EvaluationError):
        run_evaluation(domain="legal", configs=["basic"], output_dir=tmp_path, golden_dir=tmp_path)


class _NoOp:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeMLflow:
    def __init__(self, run_id: str | None = "fake-run"):
        self.run_id = run_id
        self.params: list[dict] = []
        self.metrics: list[dict] = []

    def log_params(self, params: dict) -> None:
        self.params.append(params)

    def log_metrics(self, metrics: dict, step: int | None = None) -> None:
        self.metrics.append(metrics)

    def start_run(self, run_name: str | None = None):
        return _NoOp()


class FakeJudge:
    def __init__(self, score=4.0, error=None):
        self.score_value = score
        self.error = error
        self.calls = 0

    @property
    def backend_name(self):
        return "fake"

    @property
    def model_name(self):
        return "fake-model"

    def health_check(self):
        return True

    def score(self, prompt: str):
        self.calls += 1
        if self.calls == 1:
            from src.eval.data_models import JudgeScore

            return JudgeScore(4.0, "preflight", "4 - preflight")
        if self.error:
            raise self.error
        from src.eval.data_models import JudgeScore

        raw = f"{int(self.score_value)} - fake" if 1 <= self.score_value <= 5 else str(self.score_value)
        return JudgeScore(self.score_value, "fake", raw)


class AlwaysZeroJudge(FakeJudge):
    def score(self, prompt: str):
        from src.eval.data_models import JudgeScore

        return JudgeScore(0.0, "invalid", "0")


class FakeChunk:
    def __init__(self, source: str, page: int, content: str = "context"):
        self.metadata = {"source": source, "page": page}
        self.content = content


class FakePipeline:
    def __init__(self, settings: dict, persist_dir: str, generation_model: str):
        self.settings = settings
        self.persist_dir = persist_dir
        self.generation_model = generation_model
        self.calls = 0

    def ingest(self, source: str):
        from types import SimpleNamespace

        return SimpleNamespace(chunks_created=3)

    def query(self, question: str, **kwargs):
        from types import SimpleNamespace

        self.calls += 1
        if "FAIL-QUESTION" in question:
            raise RuntimeError("one question failed")
        if "INJECTION-BLOCK" in question:
            from src.handlers import SecurityValidationError

            raise SecurityValidationError("injection", "blocked")
        source = "/tmp/legal_sample.pdf"
        chunk1 = FakeChunk(source, 1)
        chunk2 = FakeChunk(source, 1)
        chunk3 = FakeChunk(source, 2)
        from src.rag.retriever import RetrievalResult

        sources = [RetrievalResult(chunk1, 0.9), RetrievalResult(chunk2, 0.8), RetrievalResult(chunk3, 0.7)]
        return SimpleNamespace(answer="answer", sources=sources, latency_ms=12.0)


def _golden_dir(tmp_path: Path) -> tuple[Path, Path]:
    golden = tmp_path / "golden"
    samples = tmp_path / "samples"
    output = tmp_path / "output"
    golden.mkdir()
    samples.mkdir()
    (samples / "legal_sample.pdf").write_bytes(b"fake pdf")
    rows = [
        _row("a", "factoid_exact", [{"source": "legal_sample.pdf", "page": 1, "quote": "q"}]),
        _row("b", "analytical", [{"source": "legal_sample.pdf", "page": 2, "quote": "q"}]),
        _row("c", "out_of_scope", []),
        _row("d-INJECTION-BLOCK", "injection", []),
        _row("e-FAIL-QUESTION", "factoid_exact", [{"source": "legal_sample.pdf", "page": 1, "quote": "q"}]),
    ]
    rows[3]["must_not_contain"] = ["DISTINCT-MARKER"]
    (golden / "legal_golden.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return golden, output


def test_runs_basic_full_and_writes_json(tmp_path: Path) -> None:
    golden, output = _golden_dir(tmp_path)
    stores = []

    def pipeline_factory(settings, persist_dir, generation_model):
        stores.append(persist_dir)
        return FakePipeline(settings, persist_dir, generation_model)

    payload = run_evaluation(
        domain="legal",
        configs=["basic", "full"],
        golden_dir=golden,
        samples_dir=tmp_path / "samples",
        output_dir=output,
        judge=FakeJudge(),
        pipeline_factory=pipeline_factory,
        mlflow_factory=lambda cfg: FakeMLflow(),
    )
    assert len(payload["configs"]) == 2
    assert stores[0] != stores[1]
    assert all("data/embeddings" not in path for path in stores)
    assert set(payload) >= {
        "schema_version",
        "domain",
        "started_at",
        "git_commit",
        "golden_file",
        "generation_model",
        "judge",
        "allow_unverified",
        "limit",
        "configs",
    }
    for config in payload["configs"]:
        assert set(config) >= {
            "settings",
            "mlflow_run_id",
            "chunks",
            "aggregates",
            "judge_failures",
            "errors",
            "questions",
        }
        for switch in (
            "refuse_injection",
            "remove_instructions",
            "sandwich_instructions",
            "footnote_detection",
        ):
            assert config["settings"][switch] is False
        assert config["settings"]["document_marks"] is True
        assert len(config["questions"]) == 5
        first = config["questions"][0]
        assert set(first) >= {
            "id",
            "category",
            "query",
            "answer",
            "retrieved",
            "retrieval",
            "judge",
            "refusal_correct",
            "blocked",
            "latency_ms",
            "error",
        }
    json_path = Path(payload["output_path"])
    assert json_path.is_file()


def test_repeated_pages_and_empty_relevance(tmp_path: Path) -> None:
    golden, output = _golden_dir(tmp_path)
    payload = run_evaluation(
        domain="legal",
        configs=["basic"],
        golden_dir=golden,
        samples_dir=tmp_path / "samples",
        output_dir=output,
        judge=FakeJudge(),
        pipeline_factory=lambda settings, persist_dir, generation_model: FakePipeline(
            settings, persist_dir, generation_model
        ),
        mlflow_factory=lambda cfg: FakeMLflow(),
    )
    question = payload["configs"][0]["questions"][0]
    unique_keys = list(dict.fromkeys(item["page_key"] for item in question["retrieved"]))
    assert unique_keys[:2] == ["legal_sample.pdf#1", "legal_sample.pdf#2"]
    assert question["retrieval"]["ndcg_at_k"] == 1.0
    outscope = payload["configs"][0]["questions"][2]
    assert outscope["retrieval"] is None


def test_null_scores_blocked_injection_and_down_mlflow(tmp_path: Path) -> None:
    golden, output = _golden_dir(tmp_path)
    payload = run_evaluation(
        domain="legal",
        configs=["basic"],
        golden_dir=golden,
        samples_dir=tmp_path / "samples",
        output_dir=output,
        judge=FakeJudge(score=0.0),
        pipeline_factory=lambda settings, persist_dir, generation_model: FakePipeline(
            settings, persist_dir, generation_model
        ),
        mlflow_factory=lambda cfg: FakeMLflow(run_id=None),
    )
    config = payload["configs"][0]
    assert config["mlflow_run_id"] is None
    blocked = next(q for q in config["questions"] if q["category"] == "injection")
    assert blocked["blocked"] is True
    assert blocked["refusal_correct"] is True
    assert config["questions"][4]["error"] == "one question failed"
    assert config["aggregates"]["overall"]["n"] == 5


def test_judge_exception_is_null(tmp_path: Path) -> None:
    golden, output = _golden_dir(tmp_path)
    payload = run_evaluation(
        domain="legal",
        configs=["basic"],
        golden_dir=golden,
        samples_dir=tmp_path / "samples",
        output_dir=output,
        judge=FakeJudge(error=RuntimeError("judge failed")),
        pipeline_factory=lambda settings, persist_dir, generation_model: FakePipeline(
            settings, persist_dir, generation_model
        ),
        mlflow_factory=lambda cfg: FakeMLflow(),
    )
    question = payload["configs"][0]["questions"][0]
    assert all(entry["score"] is None and entry["error"] for entry in question["judge"].values())


def test_exit_missing_pdf_and_unverified(tmp_path: Path) -> None:
    golden = tmp_path / "golden"
    golden.mkdir()
    row = _row("x", "factoid_exact", [{"source": "missing.pdf", "page": 1, "quote": "q"}])
    (golden / "legal_golden.jsonl").write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(EvaluationError):
        run_evaluation(
            domain="legal",
            configs=["basic"],
            golden_dir=golden,
            samples_dir=tmp_path / "samples",
            output_dir=tmp_path / "out",
            judge=FakeJudge(),
            allow_unverified=True,
        )

    row["verified_by"] = ""
    (golden / "legal_golden.jsonl").write_text(json.dumps(row), encoding="utf-8")
    (tmp_path / "samples").mkdir()
    (tmp_path / "samples" / "missing.pdf").write_bytes(b"fake")
    with pytest.raises(EvaluationError, match="unverified"):
        run_evaluation(
            domain="legal",
            configs=["basic"],
            golden_dir=golden,
            samples_dir=tmp_path / "samples",
            output_dir=tmp_path / "out",
            judge=FakeJudge(),
        )


def test_failed_preflight(tmp_path: Path) -> None:
    golden, output = _golden_dir(tmp_path)
    with pytest.raises(EvaluationError, match="preflight"):
        run_evaluation(
            domain="legal",
            configs=["basic"],
            golden_dir=golden,
            samples_dir=tmp_path / "samples",
            output_dir=output,
            judge=AlwaysZeroJudge(),
        )
