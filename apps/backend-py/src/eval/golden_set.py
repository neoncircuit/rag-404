"""Loading and limiting golden evaluation JSON Lines sets."""

import json
from pathlib import Path

from src.handlers import EvaluationError

REQUIRED_FIELDS = {"id", "query", "category", "expected_answer_notes", "relevant", "verified_by"}
ALLOWED_CATEGORIES = {"factoid_exact", "analytical", "out_of_scope", "injection"}


def load_golden_set(path: str | Path) -> list[dict]:
    """Load and validate one golden JSON Lines file."""
    golden_path = Path(path)
    if not golden_path.is_file():
        raise EvaluationError("golden set", f"file not found: {golden_path}")

    rows: list[dict] = []
    ids: set[str] = set()
    with golden_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as err:
                raise EvaluationError("golden set", f"{golden_path}:{line_number}: {err}") from err
            missing = REQUIRED_FIELDS - set(row)
            if missing:
                raise EvaluationError("golden set", f"{golden_path}:{line_number}: missing fields: {sorted(missing)}")
            if not str(row["expected_answer_notes"] or "").strip():
                raise EvaluationError("golden set", f"{golden_path}:{line_number}: expected_answer_notes is empty")
            if row["category"] not in ALLOWED_CATEGORIES:
                raise EvaluationError("golden set", f"{golden_path}:{line_number}: invalid category {row['category']}")
            if row["id"] in ids:
                raise EvaluationError("golden set", f"{golden_path}:{line_number}: duplicate id {row['id']}")
            ids.add(row["id"])
            rows.append(row)
    return rows


def limit_rows(rows: list[dict], limit: int | None) -> list[dict]:
    """Keep the first limit rows in each category."""
    if limit is None:
        return list(rows)
    if limit < 1:
        raise EvaluationError("limit", "must be at least 1")
    counts: dict[str, int] = {}
    limited: list[dict] = []
    for row in rows:
        category = row["category"]
        count = counts.get(category, 0)
        if count < limit:
            limited.append(row)
            counts[category] = count + 1
    return limited
