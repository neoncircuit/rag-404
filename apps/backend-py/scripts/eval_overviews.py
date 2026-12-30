"""Count right answers to first questions about a document. Needs the local model and the files in data/samples/."""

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
from src.eval.mixup_eval import read_questions  # noqa: E402
from src.eval.overview_eval import score, summarize  # noqa: E402
from src.eval.run_config import CONFIGURATIONS, build_pipeline  # noqa: E402
from src.eval.summary_eval import read_partial, write_partial  # noqa: E402
from src.eval.tracking import create_tracker  # noqa: E402

QUESTIONS = "data/eval/overview_questions.jsonl"
# In a folder of its own, because the Results page reads the files beside it
FOLDER = "data/outputs/eval/overviews"


def _settings(overview: bool) -> Callable[[str], dict]:
    """Config loader for a measurement: the switch as asked, and nothing written to the audit log."""

    def load(name: str) -> dict:
        config = load_config(name)
        if name == "model_config":
            config["security"]["audit"]["enabled"] = False
            config["document_types"]["suggest"] = False
            config["advanced_rag"].setdefault("document_overview", {})["enabled"] = overview
        return config

    return load


def _run(rows: list[dict], settings: dict, partial: Path) -> list[dict]:
    """Ask about every document in a temporary store of its own. Continues an interrupted measurement."""
    setup = CONFIGURATIONS[settings["setup"]]
    options = {key: value for key, value in setup.items() if key != "chunk_strategy"}
    results = read_partial(partial, settings)
    finished = {item["document"] for item in results}
    for document in dict.fromkeys(row["document"] for row in rows if row["document"] not in finished):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            pipeline = build_pipeline(setup, folder, settings["model"])
            path = resolve_path("data") / document
            start = time.perf_counter()
            pipeline.ingest(str(path), original_name=path.name)
            item = {"document": document, "add_seconds": round(time.perf_counter() - start, 1), "questions": []}
            for row in [row for row in rows if row["document"] == document]:
                answers = []
                for _ in range(settings["repeats"]):
                    start = time.perf_counter()
                    reply = pipeline.query(row["question"], system_prompt=settings["domain"], **options)
                    seconds = round(time.perf_counter() - start, 2)
                    regions = [source.chunk.metadata.get("region") for source in reply.sources]
                    answers.append(
                        {
                            "text": reply.answer,
                            "right": score(row, reply.answer),
                            "seconds": seconds,
                            "regions": regions,
                        }
                    )
                item["questions"].append({**row, "answers": answers})
                marks = "".join("." if answer["right"] else "x" for answer in answers)
                print(f"{marks} {row['id']} | {' '.join(answers[-1]['text'].split())[:160]}", flush=True)
            overviews = [chunk.metadata.get("overview") for chunk in pipeline._vectorstore.get_index_chunks()]
            item["overview"] = next((text for text in overviews if text), None)
        results.append(item)
        write_partial(partial, settings, results)
    return results


def _log_run(payload: dict, path: Path) -> str | None:
    """Log the result to MLflow. The file is written also without it."""
    mlflow = create_tracker(get_model_config().get("mlflow", {}))
    if not mlflow.enabled:
        return None
    with mlflow.start_run(run_name=f"overview-{payload['use']}-{'on' if payload['document_overview'] else 'off'}"):
        keys = (
            "use",
            "setup",
            "domain",
            "document_overview",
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
    parser = argparse.ArgumentParser(description="Count right answers to first questions about a document")
    parser.add_argument("--use", choices=["try", "measure", "confirm"], default="measure")
    parser.add_argument("--setup", choices=sorted(CONFIGURATIONS), default="basic")
    parser.add_argument("--domain", choices=["default", "legal", "medical"], default="default")
    parser.add_argument("--overview", action="store_true", help="Turn on advanced_rag.document_overview")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args(argv)
    # MLflow otherwise retries for minutes when its server is down
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    questions = resolve_path(QUESTIONS)
    settings = {
        "use": args.use,
        "setup": args.setup,
        "domain": args.domain,
        "document_overview": args.overview,
        "model": get_model_config()["ollama"]["default_model"],
        "questions_sha256": hashlib.sha256(questions.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(json.dumps(get_prompt_config()).encode()).hexdigest(),
        "repeats": args.runs,
    }
    folder = resolve_path(FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / f"unfinished_{args.use}_{args.setup}_{'on' if args.overview else 'off'}.json"
    with patch("config.load_config", _settings(args.overview)):
        documents = _run(read_questions(questions, args.use), settings, partial)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=PROJECT_ROOT)
    rows = [row for item in documents for row in item["questions"]]
    payload = {
        **settings,
        "git_commit": commit.stdout.strip(),
        "runs": summarize(rows, [item["add_seconds"] for item in documents]),
        "documents": documents,
    }
    path = folder / f"{args.use}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    payload["mlflow_run_id"] = _log_run(payload, path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    partial.unlink(missing_ok=True)
    print(*map(json.dumps, payload["runs"]), sep="\n")
    print(f"mlflow={payload['mlflow_run_id']} json={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
