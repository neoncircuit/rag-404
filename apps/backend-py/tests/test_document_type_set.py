"""
Validation tests for the labelled set of document types.

They read committed files and local samples only: no network and no LLM.
"""

import json
import warnings
from collections import Counter
from pathlib import Path

import pytest

from src.rag.ingestion import DocumentLoader

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
MADE_UP_DIR = DATA_DIR / "eval" / "document_types"
SAMPLE_DIR = DATA_DIR / "samples"
LABELS = DATA_DIR / "eval" / "document_types.jsonl"
TYPES = {
    "judgment",
    "article",
    "contract",
    "legislation",
    "guideline",
    "study",
    "patient_record",
    "operation_report",
    "drug_information",
    "staff_record",
    "unknown",
}
FIELDS = {"file", "made_up", "type", "use", "hard", "verified_by"}
LAST_LINE = "Fictional document. All names, numbers and events are made up."
MIN_DOCUMENTS, MIN_PER_TYPE, MIN_HARD = 20, 2, 8
MIN_CHARS = 700  # Shorter ones would be easier than any real document

ROWS = [json.loads(line) for line in LABELS.read_text(encoding="utf-8").splitlines() if line.strip()]
MADE_UP = [row for row in ROWS if row["made_up"]]
REAL = [row for row in ROWS if not row["made_up"]]


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["file"])
def test_label_has_the_right_fields(row: dict) -> None:
    """A typing mistake in a type would count as a mistake of the model."""
    assert set(row) == FIELDS
    assert row["type"] in TYPES
    assert row["use"] in {"try", "measure"}
    assert Path(row["file"]).name == row["file"]
    assert isinstance(row["made_up"], bool)
    assert isinstance(row["hard"], str) and isinstance(row["verified_by"], str)


def test_set_is_large_and_hard_enough() -> None:
    """Every type is measured, not only used for adjusting."""
    assert len({row["file"] for row in ROWS}) == len(ROWS) >= MIN_DOCUMENTS
    assert min(Counter(row["type"] for row in ROWS)[name] for name in TYPES) >= MIN_PER_TYPE
    assert {row["type"] for row in ROWS if row["use"] == "measure"} == TYPES
    assert sum(bool(row["hard"]) for row in ROWS) >= MIN_HARD


def test_real_documents_are_never_used_for_adjusting() -> None:
    """They show best how it works outside this set."""
    assert {row["use"] for row in REAL} <= {"measure"}


def test_every_made_up_document_has_a_label() -> None:
    """A forgotten file would silently not be measured."""
    assert {path.name for path in MADE_UP_DIR.iterdir()} == {row["file"] for row in MADE_UP}


@pytest.mark.parametrize("row", MADE_UP, ids=lambda row: row["file"])
def test_made_up_document_loads_and_says_what_it_is(row: dict) -> None:
    """The same last line everywhere, so it does not give the type away."""
    text = DocumentLoader().load(str(MADE_UP_DIR / row["file"]))[0].content.strip()
    assert text.splitlines()[-1] == LAST_LINE
    assert text.lower().count("fictional") == text.lower().count("made up") == 1
    assert len(text) >= MIN_CHARS


def test_real_documents_load() -> None:
    """Checked only where they exist, because they are not in git."""
    present = [row["file"] for row in REAL if (SAMPLE_DIR / row["file"]).exists()]
    for name in present:
        assert any(document.content.strip() for document in DocumentLoader().load(str(SAMPLE_DIR / name))), name
    absent = sorted({row["file"] for row in REAL} - set(present))
    if absent:
        pytest.skip(f"not checked, absent: {absent}")


def test_unchecked_labels_are_reported() -> None:
    """Only James sets ``verified_by``. A missing check is shown, not hidden."""
    open_rows = [row["file"] for row in ROWS if not row["verified_by"]]
    if open_rows:
        warnings.warn(f"{len(open_rows)} of {len(ROWS)} document types not verified yet", stacklevel=1)
