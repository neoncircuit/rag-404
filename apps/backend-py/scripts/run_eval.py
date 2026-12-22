#!/usr/bin/env python3
"""Run unified legal or medical evaluation configurations."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.eval.runner import run_evaluation

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parents[1]


def parse_configs(value: str) -> list[str]:
    """Parse a comma-separated list of basic/full config names."""
    return [item.strip() for item in value.split(",") if item.strip()]


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser without loading models."""
    parser = argparse.ArgumentParser(description="Run domain golden-set evaluation")
    parser.add_argument("--domain", required=True, choices=["legal", "medical"])
    parser.add_argument("--configs", default="basic,full", help="Comma-separated basic/full")
    parser.add_argument("--limit", type=int, default=None, help="First N rows of each category")
    parser.add_argument("--allow-unverified", action="store_true")
    parser.add_argument("--model", dest="generation_model", default=None)
    parser.add_argument("--judge-backend", default=None)
    parser.add_argument("--judge-model", default=None)
    parser.add_argument("--golden-dir", default="data/eval")
    parser.add_argument("--samples-dir", default="data/samples")
    parser.add_argument("--output-dir", default="data/outputs/eval")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the requested evaluation and return a process exit code."""
    args = build_parser().parse_args(argv)
    os.chdir(PROJECT_ROOT)
    configs = parse_configs(args.configs)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    load_dotenv(PROJECT_ROOT / ".env")
    # MLflow otherwise retries for minutes when its server is down
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    try:
        payload = run_evaluation(
            domain=args.domain,
            configs=configs,
            limit=args.limit,
            allow_unverified=args.allow_unverified,
            golden_dir=args.golden_dir,
            samples_dir=args.samples_dir,
            output_dir=args.output_dir,
            generation_model=args.generation_model,
            judge_backend=args.judge_backend,
            judge_model=args.judge_model,
        )
    except Exception as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    print("evaluation_json=" + str(payload.get("output_path", "")))
    failed = False
    for block in payload["configs"]:
        total, errors = len(block["questions"]), len(block["errors"])
        print(f"{block['name']}: {total} questions, {errors} errors, {block['judge_failures']} judge failures")
        failed = failed or errors == total
    if failed:
        print("error: every question failed in at least one configuration", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
