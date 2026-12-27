"""Tests for measuring the suggested types. The model is a fake."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.eval.document_type_eval import measure, read_rows, summarize
from src.handlers.error_handler import InvalidArgumentError


def row(name: str, kind: str, made_up: bool = True, use: str = "measure") -> dict:
    """One label."""
    return {"file": name, "type": kind, "made_up": made_up, "use": use, "verified_by": "James"}


def test_summary_keeps_real_documents_apart_and_lists_mistakes() -> None:
    """Made-up documents are easier, so one number for both would look too good."""
    results = [
        {**row("a.txt", "study"), "answers": ["study", "study"]},
        {**row("b.pdf", "study", made_up=False), "answers": ["guideline", "study"]},
    ]
    summary = summarize(results)
    assert summary["runs"] == [
        {"right": 1, "documents": 2, "accuracy": 0.5, "real_right": 0, "real_documents": 1},
        {"right": 2, "documents": 2, "accuracy": 1.0, "real_right": 1, "real_documents": 1},
    ]
    assert summary["lowest_accuracy"] == 0.5
    assert summary["mistaken_for"] == {"study -> guideline": 1}


def test_measure_reads_each_document_once_per_run(tmp_path: Path) -> None:
    """The same path as an upload: load, layer 1, then the start of the text."""
    made_up, samples = tmp_path / "made", tmp_path / "samples"
    made_up.mkdir()
    samples.mkdir()
    (made_up / "a.txt").write_text("An <b>agreement</b>", encoding="utf-8")
    seen: list[tuple[str, ...]] = []

    def suggest(*contents: str) -> str:
        seen.append(contents)
        return "contract"

    results = measure([row("a.txt", "contract")], suggest, 3, made_up, samples)
    assert results[0]["answers"] == ["contract"] * 3
    assert seen == [("An agreement",)] * 3


def test_a_missing_document_stops_the_run(tmp_path: Path) -> None:
    """A smaller set without a word would change the result."""
    with pytest.raises(InvalidArgumentError, match="gone.pdf"):
        measure([row("gone.pdf", "study", made_up=False)], lambda *_: "study", 1, tmp_path, tmp_path)


def test_only_checked_rows_of_the_chosen_use_are_read(tmp_path: Path) -> None:
    """Rows for adjusting never count as a measurement."""
    path = tmp_path / "labels.jsonl"
    rows = [row("a.txt", "study"), row("b.txt", "study", use="try"), {**row("c.txt", "study"), "verified_by": ""}]
    path.write_text("\n".join(json.dumps(item) for item in rows), encoding="utf-8")
    assert [item["file"] for item in read_rows(path, "measure")] == ["a.txt"]
    assert [item["file"] for item in read_rows(path, "try")] == ["b.txt"]
    assert [item["file"] for item in read_rows(path, "measure", allow_unverified=True)] == ["a.txt", "c.txt"]
