"""
Reads the results files of evaluation runs. Only named fields are passed on, because the files also
hold raw error texts, which can contain paths or keys.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from src.handlers.error_handler import EvaluationError
from src.utils.logger import get_logger

logger = get_logger(__name__)

SCHEMA_VERSION = 1
SETTINGS = (
    "chunk_strategy",
    "use_hybrid",
    "use_hyde",
    "use_reranking",
    "rerank_candidates",
    "refuse_injection",
    "remove_instructions",
    "sandwich_instructions",
    "footnote_detection",
    "min_confidence",
)


def _measures(block: dict) -> dict:
    """
    Turn the flat ``n_<name>`` and ``mean_<name>`` fields into one entry per measure.

    Args:
        block: Aggregates of all questions or of one category.

    Returns:
        Number of questions and the measures that have a value. ``n`` is None where the file has no count.
    """
    measures = {
        key.removeprefix("mean_"): {"mean": value, "n": block.get(f"n_{key.removeprefix('mean_')}")}
        for key, value in block.items()
        if key.startswith("mean_") and isinstance(value, (int, float)) and math.isfinite(value)
    }
    return {"questions": int(block["n"]), "measures": measures}


def _configuration(block: dict) -> dict:
    """
    Pick the fields of one configuration.

    Args:
        block: Entry of ``configs`` in a results file.

    Returns:
        Settings, counts and measures. ``name`` is None in files from before names were saved.
    """
    settings = block["settings"]
    aggregates = block["aggregates"]
    return {
        "name": block.get("name"),
        "settings": {key: settings[key] for key in SETTINGS if key in settings},
        "chunks": block["chunks"],
        "mlflow_run_id": block["mlflow_run_id"],
        "judge_failures": block["judge_failures"],
        "failed_questions": len(block["errors"]),
        "overall": _measures(aggregates["overall"]),
        "categories": {name: _measures(values) for name, values in aggregates["by_category"].items()},
    }


def read_run(path: Path) -> dict:
    """
    Read one results file.

    Args:
        path: JSON file written by ``scripts/run_eval.py``.

    Returns:
        The run with its configurations.

    Raises:
        EvaluationError: If the file cannot be used.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["schema_version"] != SCHEMA_VERSION:
            raise EvaluationError("results", f"unknown version in {path.name}")
        return {
            "name": path.stem,
            "domain": data["domain"],
            "started_at": data["started_at"],
            "git_commit": data["git_commit"],
            "generation_model": data["generation_model"],
            "judge": {key: data["judge"][key] for key in ("backend", "model")},
            "limit": data["limit"],
            "allow_unverified": data["allow_unverified"],
            "configs": [_configuration(block) for block in data["configs"]],
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        raise EvaluationError("results", f"{path.name}: {type(err).__name__}") from err


def list_runs(folder: Path) -> tuple[list[dict], list[str]]:
    """
    Read every results file. One that cannot be used does not hide the others.

    Args:
        folder: Folder of the results files, which may be missing.

    Returns:
        Usable runs, newest first, and the names of the other files.
    """
    runs: list[dict] = []
    unreadable: list[str] = []
    for path in sorted(folder.glob("*.json")):
        try:
            runs.append(read_run(path))
        except EvaluationError as err:
            logger.warning("Results file skipped: %s", err)
            unreadable.append(path.stem)
    return sorted(runs, key=lambda run: str(run["started_at"]), reverse=True), unreadable
