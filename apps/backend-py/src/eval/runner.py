"""Run a domain's golden set across configurations and write the results JSON."""

from __future__ import annotations

import hashlib
import logging
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from config import get_model_config
from src.eval.execution import preflight_judge, write_json
from src.eval.golden_set import limit_rows, load_golden_set
from src.eval.judge_factory import create_judge
from src.eval.run_config import CONFIGURATIONS, run_configuration
from src.eval.tracking import create_tracker, log_configuration
from src.handlers import EvaluationError

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1


def _git_commit() -> str:
    """
    Describe the code version being evaluated.

    Returns:
        Commit hash, with "-dirty" when there are uncommitted changes, or "unknown".
    """
    command = ["git", "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*"]
    try:
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _load_verified_rows(golden_path: Path, allow_unverified: bool) -> list[dict]:
    """
    Load the golden rows, refusing unverified ones unless allowed.

    Args:
        golden_path: Golden JSONL file.
        allow_unverified: Accept rows no human has checked.

    Returns:
        All golden rows.

    Raises:
        EvaluationError: If the file is missing or invalid, or has unverified rows.
    """
    rows = load_golden_set(golden_path)
    unverified = [row["id"] for row in rows if not str(row["verified_by"] or "").strip()]
    if unverified and not allow_unverified:
        raise EvaluationError("golden set", "unverified rows: " + ", ".join(unverified))
    return rows


def _resolve_sources(rows: list[dict], samples_dir: Path) -> list[Path]:
    """
    Find every document the golden set refers to.

    Args:
        rows: All golden rows.
        samples_dir: Directory holding the documents.

    Returns:
        Distinct document paths.

    Raises:
        EvaluationError: If a document is missing or none is referenced.
    """
    names = dict.fromkeys(item["source"] for row in rows for item in row["relevant"])
    paths = [samples_dir / name for name in names]
    missing = [str(path) for path in paths if not path.is_file()]
    if missing or not paths:
        raise EvaluationError("documents", "missing: " + (", ".join(missing) or "the golden set names no source"))
    return paths


def _new_output_path(output_dir: Path, domain: str, started: datetime) -> Path:
    """
    Pick a results path that does not overwrite an earlier run.

    Args:
        output_dir: Results directory.
        domain: Evaluated domain.
        started: Start time of the run.

    Returns:
        ``<YYYYMMDD-HHMM>_<domain>.json``, with a counter if that already exists.
    """
    stem = f"{started:%Y%m%d-%H%M}_{domain}"
    path = output_dir / f"{stem}.json"
    counter = 2
    while path.exists():
        path = output_dir / f"{stem}-{counter}.json"
        counter += 1
    return path


def run_evaluation(
    *,
    domain: str,
    configs: list[str],
    limit: int | None = None,
    allow_unverified: bool = False,
    golden_dir: str | Path = "data/eval",
    samples_dir: str | Path = "data/samples",
    output_dir: str | Path = "data/outputs/eval",
    generation_model: str | None = None,
    judge_backend: str | None = None,
    judge_model: str | None = None,
    judge=None,
    pipeline_factory=None,
    mlflow_factory=create_tracker,
) -> dict:
    """
    Run one domain across the requested configurations.

    Args:
        domain: "legal" or "medical".
        configs: Keys of ``CONFIGURATIONS`` to run.
        limit: Keep only the first N rows of each category.
        allow_unverified: Accept golden rows no human has checked.
        golden_dir: Directory with the golden JSONL files.
        samples_dir: Directory with the source documents.
        output_dir: Directory for the results JSON.
        generation_model: Ollama model that answers; config default if None.
        judge_backend: Judge backend; config default if None.
        judge_model: Judge model; config default for the backend if None.
        judge: Ready judge, used by tests.
        pipeline_factory: Pipeline builder, used by tests.
        mlflow_factory: Builds the MLflow client from its config section.

    Returns:
        The results, as written to the JSON file.

    Raises:
        EvaluationError: If an input is missing or invalid, or the judge does not work.
    """
    unknown = [name for name in configs if name not in CONFIGURATIONS]
    if unknown or not configs:
        raise EvaluationError("configs", f"choose from {', '.join(CONFIGURATIONS)}; got {unknown or 'none'}")
    golden_path = Path(golden_dir) / f"{domain}_golden.jsonl"
    all_rows = _load_verified_rows(golden_path, allow_unverified)
    sources = _resolve_sources(all_rows, Path(samples_dir))
    rows = limit_rows(all_rows, limit)

    model_cfg = get_model_config()
    judge_cfg = model_cfg["advanced_rag"]["evaluation"]["judge"]
    backend = judge_backend or judge_cfg["backend"]
    judge_name = judge_model or judge_cfg[backend]["model"]
    generator = generation_model or model_cfg["ollama"]["default_model"]
    if (backend, judge_name) == ("ollama", generator):
        logger.warning("%s is judging its own answers; use another judge for results you report", generator)
    active_judge = judge or create_judge(backend, config={"model": judge_name})
    preflight_judge(active_judge)

    mlflow = mlflow_factory(model_cfg.get("mlflow", {}))
    tracking = getattr(mlflow, "enabled", True)
    if not tracking:
        logger.warning("MLflow is unavailable: results go to the JSON file only and cannot back a reported number")

    started = datetime.now(timezone.utc)
    json_path = _new_output_path(Path(output_dir), domain, started)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "domain": domain,
        "started_at": started.isoformat(),
        "git_commit": _git_commit(),
        "golden_file": {"path": str(golden_path), "sha256": hashlib.sha256(golden_path.read_bytes()).hexdigest()},
        "generation_model": generator,
        "judge": {"backend": backend, "model": judge_name, "uses_notes": True},
        "allow_unverified": allow_unverified,
        "limit": limit,
        "output_path": str(json_path),
        "configs": [],
    }
    for name in dict.fromkeys(configs):
        block = run_configuration(name, rows, active_judge, generator, domain, sources, pipeline_factory)
        run_id = log_configuration(mlflow, payload, block) if tracking else None
        payload = {**payload, "configs": [*payload["configs"], {**block, "mlflow_run_id": run_id}]}
        write_json(json_path, payload)
    return payload
