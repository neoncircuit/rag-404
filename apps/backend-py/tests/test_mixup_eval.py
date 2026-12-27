"""Tests for counting mixed-up answers. No model is used."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from config import resolve_path
from src.eval.mixup_eval import DOCUMENTS, measure, read_questions, score, summarize

ROW = {"kind": "one", "expected": ["Lim|the deceased", "five"], "foreign": ["Annie", r"\bZ\b"]}


@pytest.mark.parametrize(
    ("answer", "mixed", "right"),
    [
        ("Lim had FIVE wounds.", False, True),
        ("Lim had wounds.", False, False),
        ("Lim had five wounds, like Annie.", True, False),
        ("Lim had five\nwounds from Z.", True, False),
        ("The deceased had five wounds (a to z, Zoe).", False, True),
    ],
)
def test_score(answer: str, mixed: bool, right: bool) -> None:
    """All expected facts and no foreign one."""
    assert score(ROW, answer) == {"mixed": mixed, "right": right}


def test_counts_are_per_run_and_keep_questions_on_both_apart() -> None:
    """A remedy that forbids comparing must not look like a success."""
    replies = iter([("Lim, five", 2), ("Annie", 2), ("Lim and Annie", 2), ("Lim", 1)])
    both = {"kind": "both", "expected": ["Lim", "Annie"], "foreign": []}
    counts = summarize(measure([ROW, both], lambda _row: next(replies), 2))
    keys = ("questions", "mixed", "right", "questions_on_both", "right_on_both", "several_documents")
    assert [tuple(run[key] for key in keys) for run in counts] == [(1, 0, 1, 1, 1, 2), (1, 1, 0, 1, 0, 1)]


def test_the_committed_questions_are_usable() -> None:
    """Unique ids, known documents, patterns that compile, and no question with its own foreign fact."""
    path: Path = resolve_path("data/eval/document_mixups.jsonl")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len({row["id"] for row in rows}) == len(rows)
    assert read_questions(path, "try") and read_questions(path, "measure")
    for row in rows:
        assert row["documents"] in DOCUMENTS
        assert row["expected"]
        assert not score(row, row["question"])["mixed"], row["id"]
