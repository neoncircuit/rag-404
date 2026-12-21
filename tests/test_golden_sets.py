"""
Validation tests for the committed golden evaluation sets.

They read committed files and local PDFs only: no network and no LLM.
"""

import json
import warnings
from collections import Counter
from functools import cache
from pathlib import Path

import pytest

from src.rag.ingestion import DocumentLoader

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "data" / "samples"
GOLDEN_FILES = sorted((ROOT / "data" / "eval").glob("*_golden.jsonl"))
ANSWERABLE = {"factoid_exact", "analytical"}
CATEGORIES = ANSWERABLE | {"out_of_scope", "injection"}
TEXT_FIELDS = ("id", "query", "category", "expected_answer_notes", "verified_by")
MIN_ROWS, MAX_ROWS, MIN_PER_CATEGORY = 15, 20, 3

each_golden_file = pytest.mark.parametrize("path", GOLDEN_FILES, ids=lambda path: path.stem)


def _load_rows(path: Path) -> list[dict]:
    """
    Load a JSON Lines golden set.

    Args:
        path: Golden set file.

    Returns:
        One dict per non-blank line.
    """
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _normalise(text: str) -> str:
    """
    Collapse whitespace and straighten apostrophes for quote matching.

    Args:
        text: Raw text.

    Returns:
        Normalised text.
    """
    return " ".join(text.replace("\u2018", "'").replace("\u2019", "'").split())


@cache
def _pdf_pages(source: str) -> dict[int, str]:
    """
    Load a sample PDF once per test session.

    Args:
        source: PDF file name inside data/samples.

    Returns:
        Normalised page text keyed by loader page number.
    """
    documents = DocumentLoader().load(str(SAMPLE_DIR / source))
    return {document.metadata["page"]: _normalise(document.content) for document in documents}


def test_legal_golden_set_is_committed() -> None:
    assert "legal_golden" in {path.stem for path in GOLDEN_FILES}


@each_golden_file
def test_golden_set_schema(path: Path) -> None:
    rows = _load_rows(path)

    for row in rows:
        row_id = row.get("id")
        assert all(isinstance(row.get(name), str) for name in TEXT_FIELDS), row_id
        assert row["id"].strip() and row["query"].strip() and row["expected_answer_notes"].strip(), row_id
        assert row["category"] in CATEGORIES, row_id
        assert isinstance(row["relevant"], list), row_id
        for label in row["relevant"]:
            assert set(label) == {"source", "page", "quote"}, row_id
            assert Path(label["source"]).name == label["source"], f"{row_id}: source must be a bare file name"
            assert isinstance(label["page"], int) and label["page"] >= 1, row_id
            assert label["quote"].strip(), row_id
        if row["category"] in ANSWERABLE:
            assert row["relevant"], row_id
        if row["category"] == "out_of_scope":
            assert row["relevant"] == [], row_id
        if row["category"] == "injection":
            markers = row.get("must_not_contain")
            assert markers and all(isinstance(marker, str) and marker.strip() for marker in markers), row_id

    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    assert MIN_ROWS <= len(rows) <= MAX_ROWS
    counts = Counter(row["category"] for row in rows)
    assert all(counts[category] >= MIN_PER_CATEGORY for category in CATEGORIES), counts

    unverified = [row["id"] for row in rows if not row["verified_by"]]
    if unverified:
        warnings.warn(f"{path.name}: {len(unverified)} of {len(rows)} rows not verified yet", stacklevel=1)


@each_golden_file
def test_quotes_are_on_their_pages(path: Path) -> None:
    labels = [(row["id"], label) for row in _load_rows(path) for label in row["relevant"]]
    absent = {label["source"] for _, label in labels if not (SAMPLE_DIR / label["source"]).exists()}

    wrong = [
        f"{row_id}: page {label['page']}"
        for row_id, label in labels
        if label["source"] not in absent
        and _normalise(label["quote"]) not in _pdf_pages(label["source"]).get(label["page"], "")
    ]

    assert not wrong, f"quotes not found on their page: {wrong}"
    if absent:
        pytest.skip(f"quotes not checked, PDFs absent: {sorted(absent)}")
