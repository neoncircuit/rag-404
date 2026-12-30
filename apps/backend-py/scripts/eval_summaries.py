"""Count facts that summaries leave out or get wrong. Needs the local model and the files in data/samples/."""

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
from src.eval.run_config import CONFIGURATIONS, build_pipeline  # noqa: E402
from src.eval.summary_eval import read_partial, score, summarize, write_partial  # noqa: E402
from src.eval.tracking import create_tracker  # noqa: E402

FACTS = "data/eval/summary_facts.jsonl"
# In a folder of its own, because the Results page reads the files beside it
FOLDER = "data/outputs/eval/summaries"


def _settings(context: bool) -> Callable[[str], dict]:
    """Config loader for a measurement: the switch as asked, and nothing written to the audit log."""

    def load(name: str) -> dict:
        config = load_config(name)
        if name == "model_config":
            config["security"]["audit"]["enabled"] = False
            config["document_types"]["suggest"] = False
            config.setdefault("summaries", {}).setdefault("document_context", {})["enabled"] = context
        return config

    return load


def _run(rows: list[dict], settings: dict, partial: Path) -> list[dict]:
    """Summarize every document in a temporary store of its own. Continues an interrupted measurement."""
    results = read_partial(partial, settings)
    finished = {row["id"] for row in results}
    print("already finished:", sorted(finished), flush=True)
    for row in [row for row in rows if row["id"] not in finished]:
        with tempfile.TemporaryDirectory() as folder:
            pipeline = build_pipeline(CONFIGURATIONS["basic"], folder, settings["model"])
            path = resolve_path("data") / row["document"]
            pipeline.ingest(str(path), original_name=path.name)
            summaries = []
            for _ in range(settings["repeats"]):
                start = time.perf_counter()
                stream = pipeline.summarize_document()
                text = "".join(stream)
                seconds = round(time.perf_counter() - start, 1)
                checks = {"passed": stream.validation_passed, "warnings": stream.validation_warnings}
                summaries.append({**score(row, text), "seconds": seconds, **checks, "text": text})
                print(row["id"], seconds, summaries[-1]["missing"], "WRONG", summaries[-1]["wrong"], flush=True)
        results.append({**row, "summaries": summaries})
        write_partial(partial, settings, results)
    return results


def _log_run(payload: dict, path: Path) -> str | None:
    """Log the result to MLflow. The file is written also without it."""
    mlflow = create_tracker(get_model_config().get("mlflow", {}))
    if not mlflow.enabled:
        return None
    context = "on" if payload["document_context"] else "off"
    with mlflow.start_run(run_name=f"summaries-{payload['use']}-context-{context}"):
        keys = ("use", "document_context", "model", "git_commit", "facts_sha256", "prompt_sha256")
        mlflow.log_params({**{key: payload[key] for key in keys}, "results_json": str(path)})
        for step, counts in enumerate(payload["runs"]):
            mlflow.log_metrics({key: float(value) for key, value in counts.items()}, step=step)
        return mlflow.run_id


def main(argv: list[str] | None = None) -> int:
    """Measure, print and save the result."""
    parser = argparse.ArgumentParser(description="Count facts that summaries leave out or get wrong")
    parser.add_argument("--use", choices=["try", "measure"], default="measure")
    parser.add_argument("--context", action="store_true", help="Turn on summaries.document_context")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args(argv)
    # MLflow otherwise retries for minutes when its server is down
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    model = get_model_config()["ollama"]["default_model"]
    facts = resolve_path(FACTS)
    prompts = hashlib.sha256(json.dumps(get_prompt_config()).encode()).hexdigest()
    settings = {
        "use": args.use,
        "document_context": args.context,
        "model": model,
        "facts_sha256": hashlib.sha256(facts.read_bytes()).hexdigest(),
        "prompt_sha256": prompts,
        "repeats": args.runs,
    }
    folder = resolve_path(FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    partial = folder / f"unfinished_{args.use}_{'on' if args.context else 'off'}.json"
    with patch("config.load_config", _settings(args.context)):
        rows = _run(read_questions(facts, args.use), settings, partial)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=PROJECT_ROOT)
    payload = {
        **settings,
        "git_commit": commit.stdout.strip(),
        "runs": summarize(rows),
        "documents": rows,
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
