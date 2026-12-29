"""Count answers that mix up facts of different documents. Needs the local model and the files in data/samples/."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import get_model_config, get_prompt_config, load_config, resolve_path  # noqa: E402
from src.eval.mixup_eval import (  # noqa: E402
    DOCUMENTS,
    add_documents,
    measure,
    read_labels,
    read_questions,
    summarize,
)
from src.eval.run_config import CONFIGURATIONS, build_pipeline  # noqa: E402
from src.eval.tracking import create_tracker  # noqa: E402
from src.rag.vectorstore import ChromaVectorStore  # noqa: E402

QUESTIONS = {
    "mixups": "data/eval/document_mixups.jsonl",
    "types": "data/eval/document_type_questions.jsonl",
    "names": "data/eval/document_name_questions.jsonl",
}
# In folders of their own, because the Results page reads the files beside them
FOLDERS = {
    "mixups": "data/outputs/eval/document-mixups",
    "types": "data/outputs/eval/type-filter",
    "names": "data/outputs/eval/named-documents",
}


def _settings(marks: bool, named: bool) -> Callable[[str], dict]:
    """Config loader for a measurement: both switches as asked, and nothing written to the audit log."""

    def load(name: str) -> dict:
        config = load_config(name)
        if name == "model_config":
            config["security"]["audit"]["enabled"] = False
            config["advanced_rag"]["document_marks"]["enabled"] = marks
            config["advanced_rag"].setdefault("named_documents", {})["enabled"] = named
            # The types come from the labels, not from the model
            config["document_types"]["suggest"] = False
        return config

    return load


def _run(rows: list[dict], setup: str, model: str, runs: int, by_type: bool) -> list[dict]:
    """Ask all questions in temporary stores, one for each group of documents."""
    settings = CONFIGURATIONS[setup]
    options = {key: value for key, value in settings.items() if key != "chunk_strategy"}
    labels = read_labels(resolve_path("data/eval/document_types.jsonl"))
    results: list[dict] = []
    for group in dict.fromkeys(row["documents"] for row in rows):
        with tempfile.TemporaryDirectory() as folder:
            pipeline = build_pipeline(settings, folder, model)
            store = ChromaVectorStore(persist_directory=folder, collection_name="eval_config")
            add_documents(pipeline, store, resolve_path("data"), DOCUMENTS.get(group, labels), labels)

            def ask(row: dict, pipeline=pipeline) -> tuple[str, list[str]]:
                reply = pipeline.query(row["question"], document_types=row["types"] if by_type else None, **options)
                return reply.answer, [source.chunk.metadata["filename"] for source in reply.sources]

            results += measure([row for row in rows if row["documents"] == group], ask, runs)
    return results


def _log_run(payload: dict, path: Path) -> str | None:
    """Log the result to MLflow. The file is written also without it."""
    mlflow = create_tracker(get_model_config().get("mlflow", {}))
    if not mlflow.enabled:
        return None
    marks = "on" if payload["document_marks"] else "off"
    by_type = "on" if payload["type_filter"] else "off"
    name = f"document-{payload['question_set']}-{payload['use']}-{payload['setup']}-marks-{marks}-filter-{by_type}"
    if payload["named_documents"]:
        name += "-named"
    with mlflow.start_run(run_name=name):
        keys = (
            "question_set",
            "type_filter",
            "use",
            "setup",
            "document_marks",
            "named_documents",
            "model",
            "git_commit",
            "questions_sha256",
            "prompt_sha256",
        )
        mlflow.log_params({**{key: payload[key] for key in keys}, "results_json": str(path)})
        for step, counts in enumerate(payload["runs"]):
            mlflow.log_metrics({key: float(value) for key, value in counts.items()}, step=step)
        return mlflow.run_id


def main(argv: list[str] | None = None) -> int:
    """Measure, print and save the result."""
    parser = argparse.ArgumentParser(description="Count answers that mix up documents")
    parser.add_argument("--use", choices=["try", "measure", "confirm"], default="measure")
    parser.add_argument("--setup", choices=sorted(CONFIGURATIONS), default="basic")
    parser.add_argument("--marks", action="store_true", help="Turn on advanced_rag.document_marks")
    parser.add_argument("--set", choices=sorted(QUESTIONS), default="mixups", help="Which questions to ask")
    parser.add_argument("--filter", action="store_true", help="Search only the types that each question names")
    parser.add_argument("--named", action="store_true", help="Turn on advanced_rag.named_documents")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args(argv)
    if args.filter and args.set != "types":
        parser.error("--filter needs --set types")
    # MLflow otherwise retries for minutes when its server is down
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    config = get_model_config()
    model = config["ollama"]["default_model"]
    questions = resolve_path(QUESTIONS[args.set])
    start = time.perf_counter()
    with patch("config.load_config", _settings(args.marks, args.named)):
        rows = _run(read_questions(questions, args.use), args.setup, model, args.runs, args.filter)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=PROJECT_ROOT)
    payload = {
        "question_set": args.set,
        "type_filter": args.filter,
        "use": args.use,
        "setup": args.setup,
        "document_marks": args.marks,
        "named_documents": args.named,
        "model": model,
        "git_commit": commit.stdout.strip(),
        "questions_sha256": hashlib.sha256(questions.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(json.dumps(get_prompt_config()).encode()).hexdigest(),
        "seconds": round(time.perf_counter() - start, 1),
        "runs": summarize(rows),
        "questions": rows,
    }
    folder = resolve_path(FOLDERS[args.set])
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{args.use}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    payload["mlflow_run_id"] = _log_run(payload, path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for row in rows:
        marks = "".join("M" if answer["mixed"] else "." if answer["right"] else "x" for answer in row["answers"])
        print(f"{marks} {row['id']} ({row['answers'][0]['documents']} documents)")
    print(*map(json.dumps, payload["runs"]), sep="\n")
    print(f"seconds={payload['seconds']} mlflow={payload['mlflow_run_id']} json={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
