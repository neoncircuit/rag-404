"""
Measures how well the local model names the type of a document.
"""

import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from src.handlers.error_handler import InvalidArgumentError
from src.rag.content_validator import ContentValidator
from src.rag.ingestion import DocumentLoader
from src.utils.security_logger import SecurityAuditLogger


def read_rows(path: Path, use: str, allow_unverified: bool = False) -> list[dict]:
    """
    Read the labels, by default only those that a person has checked.

    Args:
        path: File with one label per line.
        use: ``try`` for adjusting the wording, ``measure`` for the result.
        allow_unverified: Also read labels that nobody has checked yet.

    Returns:
        Rows with this use.
    """
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [row for row in rows if row["use"] == use and (row["verified_by"] or allow_unverified)]


def measure(
    rows: list[dict], suggest: Callable[..., str], runs: int, made_up_dir: Path, samples_dir: Path
) -> list[dict]:
    """
    Ask for the type of every document, on the same text as during an upload.

    Args:
        rows: Labels.
        suggest: Gets the pages of one document and returns a type.
        runs: How often to ask about each document.
        made_up_dir: Folder of the made-up documents.
        samples_dir: Folder of the real documents.

    Returns:
        The rows, each with its ``answers``.
    """
    paths = [(made_up_dir if row["made_up"] else samples_dir) / row["file"] for row in rows]
    missing = [path.name for path in paths if not path.is_file()]
    if missing:
        raise InvalidArgumentError("documents", f"not found: {', '.join(missing)}")
    # A measurement is no upload, so it does not belong in the audit log
    validator = ContentValidator(audit_logger=SecurityAuditLogger({"enabled": False}))
    results = []
    for row, path in zip(rows, paths, strict=True):
        pages = [validator.validate_document(page.content, path.name) for page in DocumentLoader().load(str(path))]
        results.append({**row, "answers": [suggest(*pages) for _ in range(runs)]})
    return results


def summarize(results: list[dict]) -> dict:
    """
    Count the right answers of each run, with the real documents apart.

    Args:
        results: Rows from ``measure()``.

    Returns:
        Counts per run, the lowest share of right answers, and what was mistaken for what.
    """
    real = [row for row in results if not row["made_up"]]
    runs = []
    for run in range(len(results[0]["answers"])):
        right = sum(row["answers"][run] == row["type"] for row in results)
        runs.append(
            {
                "right": right,
                "documents": len(results),
                "accuracy": right / len(results),
                "real_right": sum(row["answers"][run] == row["type"] for row in real),
                "real_documents": len(real),
            }
        )
    mistakes = Counter(
        f"{row['type']} -> {answer}" for row in results for answer in row["answers"] if answer != row["type"]
    )
    return {"runs": runs, "lowest_accuracy": min(run["accuracy"] for run in runs), "mistaken_for": dict(mistakes)}
