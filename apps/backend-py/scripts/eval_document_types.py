"""Measure the suggested document types on the labelled set. Needs the local model."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.llm_models import load_llm  # noqa: E402
from config import get_model_config, get_prompt_config, resolve_path  # noqa: E402
from src.eval.document_type_eval import measure, read_rows, summarize  # noqa: E402
from src.eval.tracking import create_tracker  # noqa: E402
from src.rag.document_types import DocumentTyper  # noqa: E402

LABELS = "data/eval/document_types.jsonl"


def _log_run(payload: dict, path: Path) -> str | None:
    """Log the result to MLflow. The file is written also without it."""
    mlflow = create_tracker(get_model_config().get("mlflow", {}))
    if not mlflow.enabled:
        return None
    summary = payload["summary"]
    with mlflow.start_run(run_name=f"document-types-{payload['use']}"):
        keys = ("use", "allow_unverified", "model", "git_commit", "labels_sha256", "prompt_sha256")
        mlflow.log_params({**{key: payload[key] for key in keys}, "results_json": str(path)})
        for step, run in enumerate(summary["runs"]):
            mlflow.log_metrics({key: float(value) for key, value in run.items()}, step=step)
        mlflow.log_metrics({"lowest_accuracy": summary["lowest_accuracy"]})
        return mlflow.run_id


def main(argv: list[str] | None = None) -> int:
    """Measure, print and save the result."""
    parser = argparse.ArgumentParser(description="Measure the suggested document types")
    parser.add_argument("--use", choices=["try", "measure"], default="measure")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default=None, help="Another installed model")
    parser.add_argument("--allow-unverified", action="store_true", help="Also use labels nobody has checked")
    args = parser.parse_args(argv)
    # MLflow otherwise retries for minutes when its server is down
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    config, prompts = get_model_config(), get_prompt_config()
    labels = resolve_path(LABELS)
    llm = load_llm(config, args.model)
    typer = DocumentTyper(llm)
    start = time.perf_counter()
    rows = measure(
        read_rows(labels, args.use, args.allow_unverified),
        typer.suggest,
        args.runs,
        resolve_path("data/eval/document_types"),
        resolve_path("data/samples"),
    )
    seconds = time.perf_counter() - start
    asked = json.dumps([config["document_types"], prompts["document_type"]])
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=PROJECT_ROOT)
    payload = {
        "use": args.use,
        "allow_unverified": args.allow_unverified,
        "model": llm.model_name,
        "git_commit": commit.stdout.strip(),
        "labels_sha256": hashlib.sha256(labels.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(asked.encode()).hexdigest(),
        "seconds": round(seconds, 1),
        "summary": summarize(rows),
        "documents": rows,
    }
    # In a folder of its own, because the Results page reads the files beside it
    folder = resolve_path("data/outputs/eval/document-types")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{args.use}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    payload["mlflow_run_id"] = _log_run(payload, path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for row in rows:
        wrong = [answer for answer in row["answers"] if answer != row["type"]]
        if wrong:
            print(f"wrong: {row['file']} is {row['type']}, got {', '.join(row['answers'])}")
    print(json.dumps(payload["summary"], indent=2))
    print(f"seconds={payload['seconds']} mlflow={payload['mlflow_run_id']} json={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
