"""Tests for leaving out citations and years of decision that the model made up."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.rag.citation_check import drop_unsupported
from src.rag.document_overview import TEXT as STORED_OVERVIEW
from src.rag.retriever import RetrievalResult
from tests.test_document_overview import OUTCOME, FakeLLM, add, ask, both_paths, make, switch_to

JUDGMENT = "Lim Medical v Orchid Properties. Date of decision: 9 November 2017. The tenant must pay the balance."
MADE_UP = "Citation of that case: [2017] 1 ABC 512"


@pytest.mark.parametrize(
    "line",
    [
        MADE_UP,
        "- **Citation:** [2017] 1 ABC 22",
        "Title: Lim Medical v Orchid Properties (2017) SGHC 512",
        "Citation of that case: [2017] EWCA Civ 1234",
        "Citation of that case: [2017] 1 S.L.R.(R) 512",
        "Year of the decision: 2016",
        "- **Year of the Decision:** 2016 (from the citation)",
    ],
)
def test_a_line_the_document_does_not_support_is_left_out(line: str) -> None:
    text = f"Title: Lim Medical\n{line}\nCourt and judge: High Court"
    assert drop_unsupported(text, JUDGMENT) == "Title: Lim Medical\nCourt and judge: High Court"


@pytest.mark.parametrize(
    ("line", "document"),
    [
        ("Citation of that case: [1972] SGCA 5 Cr App 22/1970", "Wong Mimi v PP\n[1972] SGCA\n5\nCr App 22/1970"),
        ("Citation of that case: [1993] 3 SLR 317 (Pang’s case)", "1 [1993] 3\nSLR 317 (hereinafter “Pang’s case”)."),
        ("- Citation: [2007] SGHC 77", "PP v Tan Chor Jin\n[2007]\nSGHC 77"),
        ("Citation: [1993] 3 SLR 317", "[1993] 3 S.L.R. 317"),
        ("Citation: [1993] 3 S.L.R. 317", "(1993) 3 SLR 317."),
        ("Citation: [2019] SGCA(I) 5", "[2019] SGCA(I) 5"),
        ("Cases: [2006] SGHC 9 and [2007] SGHC 77", "[2007] SGHC 77 follows [2006] SGHC 9."),
        ("Year of the decision: 1993 (as indicated in the citation)", "[1993] 3 SLR 317"),
    ],
)
def test_a_line_the_document_supports_stays(line: str, document: str) -> None:
    assert drop_unsupported(line, document) == line


@pytest.mark.parametrize(
    ("line", "document"),
    [
        ("Citation: [2006] SGHC 9", "[2006] SGHC 91"),
        ("Citation: [2006] SGHC 91", "[2006] SGHC 9 1"),
        ("Citation: [1993] 3 SLR 317", "[1993] 13 SLR 317"),
        ("Citation: [1993] 3 SLR 317", "[1993] SLR 317"),
        ("Citation: [1993] 3 SLR 317", "19933 SLR 317"),
        ("Citation: [2006] SGHC 9", "[2006] SGHCR 9"),
        ("Cases: [2006] SGHC 9 and [2007] SGHC 77", "[2006] SGHC 9"),
        ("Year of the decision: 2017", "Claim No. 12017 for S$20175"),
    ],
)
def test_numbers_and_letters_must_be_the_same_as_a_whole(line: str, document: str) -> None:
    assert drop_unsupported(line, document) == ""


@pytest.mark.parametrize(
    "line",
    [
        "Citation of that case: Not applicable",
        "Year of the decision: Not applicable.",
        "Date of the document: [1994] 171 – 182",
        "Date of the document: 3 May 2031",
        "What happened: Took Leng How (2031) was charged on 7 October 2030 with 3 counts.",
        "",
    ],
)
def test_other_lines_are_not_checked(line: str) -> None:
    text = f"  Title: Lim Medical  \n\n{line}\n"
    assert drop_unsupported(text, JUDGMENT) == text


@both_paths
def test_the_overview_of_a_question_has_no_made_up_citation(tmp_path: Path, streaming: bool) -> None:
    llm = FakeLLM(f"Title: Lim Medical\n{MADE_UP}\nYear of the decision: 2016\nCourt: High Court", OUTCOME)
    pipeline = make(tmp_path, llm)
    add(pipeline, tmp_path, f"{JUDGMENT} {OUTCOME}")
    overview = ask(pipeline, "Who?", streaming).sources[-1].chunk.content
    quote = f'Outcome, in the words of the document: "{OUTCOME}"'
    assert overview == f"Title: Lim Medical\nCourt: High Court\n\n{quote}"
    assert overview in llm.prompts[-1] and "ABC 512" not in llm.prompts[-1]


@both_paths
def test_an_overview_stored_before_the_check_is_corrected(tmp_path: Path, streaming: bool) -> None:
    llm = FakeLLM()
    pipeline = make(tmp_path, llm, enabled=False)
    add(pipeline, tmp_path, JUDGMENT)
    collection = pipeline._vectorstore._collection
    stored = collection.get(include=["metadatas"])
    old = {**stored["metadatas"][0], STORED_OVERVIEW: f"Title: Lim Medical\n{MADE_UP}"}
    collection.update(ids=stored["ids"][:1], metadatas=[old])
    switch_to(pipeline, True)
    assert ask(pipeline, "Who?", streaming).sources[-1].chunk.content == "Title: Lim Medical"
    assert llm.sheets_written == 0


@both_paths
def test_an_overview_with_nothing_left_is_not_given(tmp_path: Path, streaming: bool) -> None:
    pipeline = make(tmp_path, FakeLLM(MADE_UP))
    add(pipeline, tmp_path, JUDGMENT)
    assert len(ask(pipeline, "Who?", streaming).sources) == 1


def test_a_citation_outside_the_found_passages_counts(tmp_path: Path) -> None:
    """Only some passages go with a question, but the whole document is compared."""
    line = "Citation of that case: [1993] 3 SLR 317"
    pipeline = make(tmp_path, FakeLLM(line))
    filler = " ".join(f"Sentence number {number} of the article." for number in range(50))
    add(pipeline, tmp_path, f"{filler} See [1993] 3 SLR 317.")
    first, *_, last = pipeline._vectorstore.get_index_chunks()
    assert "SLR" not in first.content and "SLR" in last.content
    _, overview = pipeline._overviews.add([RetrievalResult(chunk=first, score=0.9)])
    assert overview.chunk.content == line
