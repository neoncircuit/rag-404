"""Tests for the scoring of summaries. Nothing here needs a model."""

from __future__ import annotations

import re
from pathlib import Path

from config import resolve_path
from src.eval.mixup_eval import read_questions
from src.eval.summary_eval import read_partial, score, summarize, write_partial

ROW = {"id": "a", "facts": {"accused": "Tan Chor Jin", "year": r"\b2007\b"}, "wrong": {"outcome": "was acquitted"}}


def test_score_names_what_is_missing_and_wrong() -> None:
    assert score(ROW, "tan chor\njin, 2007.") == {"missing": [], "wrong": []}
    assert score(ROW, "He was acquitted in 20071.") == {"missing": ["accused", "year"], "wrong": ["outcome"]}


def test_summarize_counts_each_run() -> None:
    rows = [
        {
            "facts": ROW["facts"],
            "summaries": [
                {"missing": [], "wrong": [], "seconds": 10},
                {"missing": ["year"], "wrong": ["outcome"], "seconds": 20},
            ],
        },
        {
            "facts": {"x": "x"},
            "summaries": [{"missing": ["x"], "wrong": [], "seconds": 30}, {"missing": [], "wrong": [], "seconds": 40}],
        },
    ]
    assert summarize(rows) == [
        {"facts": 3, "found": 2, "wrong": 0, "seconds": 40},
        {"facts": 3, "found": 2, "wrong": 1, "seconds": 60},
    ]


def test_committed_facts_are_valid() -> None:
    path: Path = resolve_path("data/eval/summary_facts.jsonl")
    rows = [*read_questions(path, "try"), *read_questions(path, "measure")]
    assert len(rows) == 7 and len({row["id"] for row in rows}) == 7
    for row in rows:
        assert row["facts"] and row["document"].startswith("samples/")
        for pattern in [*row["facts"].values(), *row["wrong"].values()]:
            re.compile(pattern)


def test_wrong_year_of_the_article_is_noticed() -> None:
    row = read_questions(resolve_path("data/eval/summary_facts.jsonl"), "try")[0]
    for text in (
        "The 1994 High Court case in Singapore, Pang Koi Fa v Lim Djoe Phing,",
        "In 1994, the court ruled in Pang Koi Fa",
        "Pang Koi Fa v Lim Djoe Phing (1985), McLoughlin",
    ):
        assert score(row, text)["wrong"] == ["case_year"], text
    for text in (
        "Pang Koi Fa v Lim Djoe Phing [1993] 3 SLR 317",
        "An article from 1994 in the Singapore Journal of Legal Studies.",
    ):
        assert score(row, text)["wrong"] == [], text


def test_finished_documents_survive_a_restart(tmp_path: Path) -> None:
    """A measurement takes hours, and the computer may stop meanwhile."""
    path, settings = tmp_path / "partial.json", {"model": "m", "prompt_sha256": "1"}
    assert read_partial(path, settings) == []
    write_partial(path, settings, [{"id": "a", "summaries": []}])
    assert read_partial(path, settings) == [{"id": "a", "summaries": []}]
    assert read_partial(path, {**settings, "prompt_sha256": "2"}) == []


def test_half_written_file_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "partial.json"
    path.write_text('{"settings": {', encoding="utf-8")
    assert read_partial(path, {}) == []
