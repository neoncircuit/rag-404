"""Tests for counting mixed-up answers. No model is used."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from config import resolve_path
from src.eval.mixup_eval import DOCUMENTS, add_documents, measure, read_labels, read_questions, score, summarize
from src.rag.document_types import type_names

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
    two = ["a.pdf", "b.pdf"]
    replies = iter([("Lim, five", two), ("Annie", two), ("Lim and Annie", two), ("Lim", ["a.pdf", "a.pdf"])])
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


def test_counts_the_right_document_among_the_passages_and_answers_of_another_type() -> None:
    """The passages show whether a filter helped, without judging the wording. A filter may also hide the answer."""
    row = {**ROW, "source": "a.pdf|c.pdf"}
    hidden = {**ROW, "kind": "elsewhere", "source": "d.pdf"}
    replies = iter([("Lim, five", ["b.pdf", "c.pdf"]), ("Lim, five", ["b.pdf"]), ("Lim, five", ["d.pdf"]), ("No", [])])
    counts = summarize(measure([row, hidden], lambda _row: next(replies), 2))
    keys = ("questions", "found", "questions_elsewhere", "right_elsewhere")
    assert [tuple(run[key] for key in keys) for run in counts] == [(1, 1, 1, 1), (1, 0, 1, 0)]


def test_documents_get_the_type_that_a_person_gave(tmp_path: Path) -> None:
    """The filter is measured apart from the suggested types."""
    store, pipeline = MagicMock(), MagicMock()
    store.update_document_metadata.return_value = 1
    store.list_documents.return_value = [{"document_id": "1", "filename": "a.txt"}]
    add_documents(pipeline, store, tmp_path, ["samples/a.txt"], {"samples/a.txt": "judgment"})
    pipeline.ingest.assert_called_once_with(str(tmp_path / "samples/a.txt"), original_name="a.txt")
    store.update_document_metadata.assert_called_once_with(
        "1", {"document_type": "judgment", "document_type_by": "user"}
    )


def test_the_type_questions_fit_the_labels() -> None:
    """The answer is in a document of the chosen type, except where the question says it is elsewhere."""
    labels = read_labels(resolve_path("data/eval/document_types.jsonl"))
    types = {Path(name).name: label for name, label in labels.items()}
    rows = read_questions(resolve_path("data/eval/document_type_questions.jsonl"), "measure")
    assert len({row["id"] for row in rows}) == len(rows)
    for row in rows:
        assert set(row["types"]) <= set(type_names())
        for source in row["source"].split("|"):
            assert (types[source] in row["types"]) is (row["kind"] == "one"), row["id"]
        assert not score(row, row["question"])["mixed"], row["id"]
        assert row["kind"] == "elsewhere" or not score(row, row["question"])["right"], row["id"]


def test_a_document_without_a_label_stays_unlabelled(tmp_path: Path) -> None:
    """Cases can be measured before a person has labelled them."""
    store, pipeline = MagicMock(), MagicMock()
    store.list_documents.return_value = [{"document_id": "1", "filename": "new.pdf"}]
    add_documents(pipeline, store, tmp_path, ["samples/new.pdf"], {})
    store.update_document_metadata.assert_not_called()


def test_the_name_questions_are_usable() -> None:
    """Known sources, both uses, and no question that answers itself or has a fact of another case."""
    path = resolve_path("data/eval/document_name_questions.jsonl")
    rows = [*read_questions(path, "try"), *read_questions(path, "measure"), *read_questions(path, "confirm")]
    assert len({row["id"] for row in rows}) == len(rows)
    files = {Path(name).name for name in DOCUMENTS["cases"]}
    for row in rows:
        assert row["documents"] == "cases"
        assert set(row["source"].split("|")) <= files, row["id"]
        assert not score(row, row["question"])["mixed"], row["id"]
        assert row["kind"] == "both" or not score(row, row["question"])["right"], row["id"]
