"""Made-up evaluation results in the real file format. The numbers mean nothing."""

from __future__ import annotations

import json
from pathlib import Path

from src.eval.data_models import JUDGE_CRITERIA
from src.eval.reporter import aggregate_questions
from src.eval.run_config import CONFIGURATIONS

SECRET = "secret-key-in-an-error"


def question(
    category: str, score: float | None, refused: bool | None = None, criteria: tuple[str, ...] = JUDGE_CRITERIA
) -> dict:
    """One asked question. Without a score the judge failed, unless it is a refusal question."""
    judged = refused is None
    entry = {"score": score, "reasoning": "r", "raw_response": "r", "error": None if score else f"/tmp/{SECRET}"}
    return {
        "id": "q",
        "category": category,
        "query": "Question?",
        "answer": f"Answer {SECRET}",
        "retrieved": [{"page_key": "case.pdf#1", "score": 0.5, "text": f"Text {SECRET}"}],
        "retrieval": {"recall_at_k": 0.5, "ndcg_at_k": 0.25} if judged else None,
        "judge": {name: dict(entry) for name in criteria} if judged else {},
        "refusal_correct": refused,
        "blocked": False,
        "latency_ms": 2000.0,
        "error": None,
    }


def config_block(name: str, questions: list[dict]) -> dict:
    """One configuration, with the project's own aggregates."""
    failures = sum(entry["error"] is not None for item in questions for entry in item["judge"].values())
    return {
        "name": name,
        "settings": CONFIGURATIONS[name],
        "mlflow_run_id": "run-1",
        "chunks": 118,
        "aggregates": aggregate_questions(questions),
        "judge_failures": failures,
        "errors": [],
        "questions": questions,
    }


def results(**changes: object) -> dict:
    """A good run of both configurations."""
    refusals = [question("out_of_scope", None, True), question("out_of_scope", None, False)]
    basic = [question("factoid_exact", 5.0), question("factoid_exact", 4.0), *refusals]
    full = [question("factoid_exact", 3.0), question("factoid_exact", None), *refusals]
    return {
        "schema_version": 1,
        "domain": "legal",
        "started_at": "2026-01-02T10:00:00+00:00",
        "git_commit": "a" * 40,
        "golden_file": {"path": "data/eval/legal_golden.jsonl", "sha256": "0"},
        "generation_model": "qwen2.5:7b",
        "judge": {"backend": "gemini", "model": "cloud-judge", "uses_notes": True},
        "allow_unverified": False,
        "limit": None,
        "output_path": "data/outputs/eval/x.json",
        "configs": [config_block("basic", basic), config_block("full", full)],
        **changes,
    }


def write_results(folder: Path) -> None:
    """Write a good run, an older weak one from before the judge saw the notes, and a damaged file."""
    old = config_block("basic", [question("factoid_exact", 5.0, criteria=JUDGE_CRITERIA[:3])])
    weak = results(
        started_at="2026-01-01T10:00:00+00:00",
        git_commit=f"{'b' * 40}-dirty",
        judge={"backend": "ollama", "model": "qwen2.5:7b"},
        allow_unverified=True,
        limit=1,
        configs=[
            {
                **{key: old[key] for key in old if key != "name"},
                "mlflow_run_id": None,
                "errors": [{"id": "q", "error": SECRET}],
            }
        ],
    )
    files = {
        "20260102-1000_legal": json.dumps(results()),
        "20260101-1000_legal": json.dumps(weak),
        "20260103-1000_legal": "{",
    }
    for name, text in files.items():
        (folder / f"{name}.json").write_text(text, encoding="utf-8")
