"""Tests for keeping the footnotes of a PDF apart from its main text."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from config import get_model_config, resolve_path
from src.rag.ingestion import DocumentLoader
from src.rag.pdf_regions import label_region
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore
from tests.pdf_factory import Line, write_pdf

ON = {"footnote_detection": True}
BODY: list[Line] = [
    (10, 700, "The court allowed the claim of the mother.18"),
    (10, 688, "The judge followed an earlier decision about nervous shock."),
    (10, 676, "The defendant broke a duty of care to the plaintiff."),
]
NOTES: list[Line] = [
    (8, 120, "18 In another case, a boy of 13 years died in an infirmary."),
    (8, 110, "His mother was allowed to claim as well."),
    (8, 100, "19 Ibid, at 333."),
]
LABEL = "[Footnote on page 1. It may be about another case or source than the main text.]"


SUBJECTS = ("mother", "doctor", "nurse", "judge", "insurer", "hospital", "witness", "driver", "employer")


def _page(number: int, *extra: Line) -> list[Line]:
    """Main text that differs from page to page, as in a real document."""
    subject = SUBJECTS[number - 1]
    return [(size, height, text.replace("The ", f"The {subject} said that the ")) for size, height, text in BODY] + [
        *extra
    ]


def _load(path: Path, *pages: list[Line], **settings: bool) -> list[tuple[str | None, int, str]]:
    """Load a made-up PDF and return region, page and text of each document."""
    documents = DocumentLoader(pdf_config={**ON, **settings}).load(write_pdf(path / "case.pdf", list(pages)))
    return [(doc.metadata.get("region"), doc.metadata["page"], doc.content) for doc in documents]


def _text(lines: list[Line]) -> str:
    """Join lines without spaces, because pypdf decides about the breaks."""
    return "".join("".join(text.split()) for _, _, text in lines)


def _regions(loaded: list[tuple[str | None, int, str]]) -> list[tuple[str | None, int, str]]:
    """Drop the white space of loaded documents."""
    return [(region, page, "".join(text.split())) for region, page, text in loaded]


def test_footnotes_become_their_own_document(tmp_path: Path) -> None:
    """The main text keeps no region, so its metadata stays as before."""
    loaded = _load(tmp_path, BODY + NOTES)
    assert _regions(loaded) == [(None, 1, _text(BODY)), ("footnote", 1, _text(NOTES))]


def test_all_parts_of_a_file_share_its_id(tmp_path: Path) -> None:
    """Deleting or replacing the document must reach its footnotes."""
    documents = DocumentLoader(pdf_config=ON).load(write_pdf(tmp_path / "case.pdf", [_page(1, *NOTES), _page(2)]))
    assert len(documents) == 3
    assert len({document.document_id for document in documents}) == 1


@pytest.mark.parametrize(
    "extra",
    [
        [(8, 750, "174 Journal of Legal Studies")],
        [(6, 704, "18")],
        [(8, 600, "1 A quotation in small print."), (10, 580, "The main text goes on below it.")],
        [(8, 120, "Printed in Singapore")],
        [(8, 30, "174")],
        [],
    ],
    ids=["header", "raised number", "quotation", "no footnote number", "page number", "nothing small"],
)
def test_page_without_footnotes_stays_whole(tmp_path: Path, extra: list[Line]) -> None:
    """When in doubt, nothing changes."""
    ((region, _, text),) = _load(tmp_path, BODY + extra)
    assert region is None
    assert "".join(text.split()) == _text(BODY + extra)


def test_page_that_is_mostly_small_print_stays_whole(tmp_path: Path) -> None:
    """A schedule with numbered terms under a large heading is not a page of footnotes."""
    terms: list[Line] = [
        (8, 600 - 10 * n, f"{n} The seller must deliver the goods within the time in clause {n}.") for n in range(1, 30)
    ]
    schedule: list[Line] = [(10, 700, "Schedule"), *terms]
    loaded = _load(tmp_path, *[BODY * 10] * 3, schedule)
    assert [region for region, _, _ in loaded] == [None] * 4


@pytest.mark.parametrize("size", [8, 10])
def test_running_footer_is_no_footnote_and_hides_none(tmp_path: Path, size: int) -> None:
    """A footer repeats at the same height, with another number. In body size it is the lowest body text."""
    notes = {n: [*NOTES[:2], (8, 100, f"19 See the {SUBJECTS[n]} case.")] for n in (1, 3, 4)}
    pages = [
        _page(n, *notes.get(n, []), (size, 30, f"{n} Journal of Legal Studies, page {n} of 4")) for n in range(1, 5)
    ]
    loaded = _regions(_load(tmp_path, *pages))
    assert [(region, page) for region, page, _ in loaded] == [
        (None, 1), ("footnote", 1), (None, 2), (None, 3), ("footnote", 3), (None, 4), ("footnote", 4)
    ]  # fmt: skip
    assert all(("JournalofLegalStudies" in text) == (region is None) for region, _, text in loaded)
    assert all(text == _text(notes[page]) for region, page, text in loaded if region)


def test_similar_last_footnotes_are_not_a_footer(tmp_path: Path) -> None:
    """Short notes such as "Ibid" can stand at the same height on two pages of a long document."""
    pages = [_page(n, *([(8, 100, f"{n} Ibid, at {n}.")] if n in (2, 7) else [])) for n in range(1, 10)]
    loaded = _load(tmp_path, *pages)
    assert [page for region, page, _ in loaded if region] == [2, 7]


@pytest.mark.parametrize("settings", [None, {}, {"footnote_detection": False}])
def test_off_or_missing_changes_nothing(tmp_path: Path, settings: dict | None) -> None:
    """None reads the shipped config, which is off."""
    path = write_pdf(tmp_path / "case.pdf", [BODY + NOTES])
    (document,) = DocumentLoader(pdf_config=settings).load(path)
    assert "region" not in document.metadata
    assert "".join(document.content.split()) == _text(BODY + NOTES)


def test_shipped_config_is_off() -> None:
    """New features ship disabled (AGENTS.md rule 4)."""
    assert get_model_config()["ingestion"]["pdf"]["footnote_detection"] is False


def test_text_from_ocr_is_left_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The font sizes in recognised text are guesses."""
    path = write_pdf(tmp_path / "scan.pdf", [BODY + NOTES])
    copy = write_pdf(tmp_path / "copy.pdf", [BODY + NOTES])
    monkeypatch.setattr("src.rag.ingestion.run_pdf_ocr", lambda *args, **kwargs: copy)
    ocr = {"enabled": True, "backend": "tesseract", "trigger": "always"}
    (document,) = DocumentLoader(ocr_config=ocr, pdf_config=ON).load(path)
    assert "region" not in document.metadata


def test_quality_counts_pages_not_parts(tmp_path: Path) -> None:
    """One empty page of two must still give the warning."""
    documents = DocumentLoader(pdf_config=ON).load(write_pdf(tmp_path / "case.pdf", [(BODY + NOTES) * 5, []]))
    report = DocumentLoader.assess_pdf_quality(documents, 2)
    assert (len(documents), report["extracted_pages"], report["status"]) == (2, 1, "warning")


def test_sample_article_keeps_every_character() -> None:
    """Pages 8 and 9 of the article have no footnotes."""
    path = resolve_path("data/samples/1487-1994-sjls-jul-171.pdf")
    if not path.is_file():
        pytest.skip("sample article not downloaded")
    before = DocumentLoader(pdf_config={}).load(str(path))
    after = DocumentLoader(pdf_config=ON).load(str(path))

    notes = {doc.metadata["page"]: doc.content for doc in after if doc.metadata.get("region") == "footnote"}
    assert sorted(notes) == [1, 2, 3, 4, 5, 6, 7, 10, 11, 12]
    assert notes[4].startswith("17 39 Cal 3d 159")
    for page in before:
        parts = [doc.content for doc in after if doc.metadata["page"] == page.metadata["page"]]
        assert sorted("".join(parts)) == sorted(page.content)


def test_label_names_a_footnote_only() -> None:
    """Other text reaches the model as before."""
    assert label_region("Text.", {"page": 1}) == "Text."
    assert label_region("Text.", {"page": 1, "region": "footnote"}) == f"{LABEL}\nText."


@pytest.fixture
def pipeline(tmp_path: Path) -> RAGPipeline:
    """Pipeline with a model that answers on topic."""
    llm = MagicMock(model_name="fake", context_size=4096)
    llm.generate.return_value = "The court allowed the claim."
    llm.generate_stream.side_effect = lambda *args, **kwargs: iter(["The court allowed the claim."])
    llm.count_tokens.return_value = 1
    embedding = MagicMock(model_name="fake")
    embedding.embed_documents.side_effect = lambda texts, **kwargs: [[1.0, 0.0]] * len(texts)
    embedding.embed_query.return_value = [1.0, 0.0]
    return RAGPipeline(llm, embedding, ChromaVectorStore(persist_directory=str(tmp_path / "chroma")))


@pytest.mark.parametrize("is_on", [True, False])
def test_all_three_paths_name_the_footnote(pipeline: RAGPipeline, tmp_path: Path, is_on: bool) -> None:
    """The label is only in the prompt, never in the text shown as a source."""
    pipeline._loader = DocumentLoader(pdf_config={"footnote_detection": is_on})
    pipeline.ingest(write_pdf(tmp_path / "case.pdf", [BODY + NOTES]))

    response = pipeline.query("What did the court allow?")
    streams = [pipeline.query_stream("What did the court allow?"), pipeline.summarize_document()]
    for stream in streams:
        assert "".join(stream) == response.answer

    calls = pipeline._llm.generate.call_args_list + pipeline._llm.generate_stream.call_args_list
    assert [call.args[0].count(LABEL) for call in calls] == [int(is_on)] * 3
    for sources in (response.sources, streams[0].sources):
        assert [s.chunk.metadata.get("region") for s in sources].count("footnote") == int(is_on)
        assert all("[Footnote" not in source.chunk.content for source in sources)
