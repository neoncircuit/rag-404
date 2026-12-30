"""Tests for counting right answers to the questions that people ask first."""

from __future__ import annotations

import re

import pytest

from config import resolve_path
from src.eval.mixup_eval import read_questions
from src.eval.overview_eval import is_wrong, score, summarize

ONE = {"kind": "one", "expected": ["neurosurgeon"]}
NONE = {"kind": "none", "expected": []}


@pytest.mark.parametrize(
    ("answer", "right"),
    [
        ("Lim Djoe Phing is a neurosurgeon [1].", True),
        ("He is a neurosurgeon. The context does not mention where he worked.", True),
        ("He is a doctor.", False),
        ("The context does not specify his job. It mentions a neurosurgeon.", False),
        ("The provided context doesn\u2019t state it, but he may be a neurosurgeon.", False),
    ],
)
def test_an_answer_needs_the_fact_and_must_not_begin_by_saying_it_is_missing(answer: str, right: bool) -> None:
    assert score(ONE, answer) is right


@pytest.mark.parametrize(
    ("answer", "right"),
    [
        ("The context does not mention his salary.", True),
        ("There is no information about it.", True),
        ("I don't have enough confidence in the retrieved context to answer this question.", True),
        ("He earned $900 a month [2].", False),
        ("", False),
    ],
)
def test_a_question_without_an_answer_must_get_none(answer: str, right: bool) -> None:
    assert score(NONE, answer) is right


def test_a_false_outcome_is_never_right() -> None:
    row = {"kind": "one", "expected": ["guilty"], "wrong": "not guilty"}
    assert score(row, "She was found guilty.") and not is_wrong(row, "She was found guilty.")
    assert not score(row, "She was found not guilty.") and is_wrong(row, "She was found not guilty.")


def test_counts_each_run_and_keeps_both_kinds_apart() -> None:
    def answers(*right: bool) -> list[dict]:
        return [{"text": "Yes." if item else "Acquitted.", "right": item, "seconds": 2.0} for item in right]

    rows = [{**ONE, "wrong": "acquitted", "answers": answers(True, False)}, {**NONE, "answers": answers(True, True)}]
    first, second = summarize(rows, [1.0, 4.0])
    assert (first["questions"], first["right"], first["questions_without_answer"], first["said_so"]) == (1, 1, 1, 1)
    assert (second["right"], second["said_so"]) == (0, 1)
    assert (first["false_statements"], second["false_statements"]) == (0, 1)
    assert (first["seconds_per_answer"], first["seconds_per_document"]) == (2.0, 2.5)


def test_question_set_is_complete() -> None:
    path = resolve_path("data/eval/overview_questions.jsonl")
    tried, measured = read_questions(path, "try"), read_questions(path, "measure")
    assert len(measured) >= 40 and len({row["document"] for row in measured}) >= 4
    # The demo article is for trying out only, or the result would be the one the wording was adjusted to
    assert {row["document"] for row in tried} == {"samples/1487-1994-sjls-jul-171.pdf"}
    assert not {row["document"] for row in tried} & {row["document"] for row in measured}
    confirmed = read_questions(path, "confirm")
    assert not {row["document"] for row in confirmed} & {row["document"] for row in [*tried, *measured]}
    rows = [*tried, *measured, *confirmed]
    assert len({row["id"] for row in rows}) == len(rows)
    for row in rows:
        assert bool(row["expected"]) is (row["kind"] == "one")
        assert all(re.compile(item) for item in [*row["expected"], row.get("wrong", "x")])
    assert {row["document"] for row in measured if row["kind"] == "none"} == {row["document"] for row in measured}
