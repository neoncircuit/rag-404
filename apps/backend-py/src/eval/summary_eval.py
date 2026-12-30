"""
Counts facts that a summary leaves out or gets wrong.
"""

import json
import re
from pathlib import Path


def score(row: dict, summary: str) -> dict[str, list[str]]:
    """
    Compare one summary with the facts of its document.

    Args:
        row: Document with ``facts`` (should appear) and ``wrong`` (must not). Both map names to patterns.
        summary: Text of the summary.

    Returns:
        Names of the ``missing`` facts and of the ``wrong`` statements.
    """
    text = " ".join(summary.split())
    return {
        "missing": [name for name, pattern in row["facts"].items() if not re.search(pattern, text, re.IGNORECASE)],
        "wrong": [name for name, pattern in row["wrong"].items() if re.search(pattern, text, re.IGNORECASE)],
    }


def summarize(rows: list[dict]) -> list[dict[str, float]]:
    """
    Add up the documents for each run.

    Args:
        rows: Documents with ``facts`` and their ``summaries``, one for each run.

    Returns:
        For each run the number of facts, those found, wrong statements, and seconds.
    """
    totals = []
    for run in zip(*(row["summaries"] for row in rows), strict=True):
        facts = sum(len(row["facts"]) for row in rows)
        totals.append(
            {
                "facts": facts,
                "found": facts - sum(len(summary["missing"]) for summary in run),
                "wrong": sum(len(summary["wrong"]) for summary in run),
                "seconds": round(sum(summary["seconds"] for summary in run), 1),
            }
        )
    return totals


def write_partial(path: Path, settings: dict, rows: list[dict]) -> None:
    """
    Keep the documents that are finished, in case the measurement is interrupted.

    Args:
        path: File to replace.
        settings: Everything that changes the result.
        rows: Finished documents.
    """
    new = path.with_suffix(".tmp")
    new.write_text(json.dumps({"settings": settings, "documents": rows}, ensure_ascii=False), encoding="utf-8")
    new.replace(path)


def read_partial(path: Path, settings: dict) -> list[dict]:
    """
    Read the finished documents of an interrupted measurement.

    Args:
        path: File from ``write_partial()``.
        settings: Settings of this measurement.

    Returns:
        Finished documents. Empty if there is no file, it is damaged, or it was made with other settings.
    """
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return saved["documents"] if saved.get("settings") == settings else []
