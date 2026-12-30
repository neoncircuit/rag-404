"""
Keep the footnotes of a PDF apart from its main text, by font size and position.

A page stays whole unless it clearly has footnotes: small text below the last line of
body-sized text, with a footnote number at the start of a line.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from pypdf import PageObject, PdfReader

from config import get_model_config

if TYPE_CHECKING:
    from src.rag.ingestion import Document

FOOTNOTE = "footnote"
OVERVIEW = "overview"  # Not a part of the document: written by the model, see document_overview.py

# Footnotes are usually 80% of the body size
SMALL_SHARE = 0.9
# A page with less body-sized text is something else, such as a schedule in small print
MIN_BODY_SHARE = 0.25
# A footer may stand on odd or even pages only, or be missing on some
MIN_FOOTER_SHARE = 1 / 3
# "17 See", "3Ibid", "* The author"
_FOOTNOTE_START = re.compile(r"^\s*(?:\d{1,3}|[*†‡§¶])\s*[^\s\d]*[^\W\d_]", re.MULTILINE)


@dataclass(frozen=True)
class _Run:
    """
    A piece of text with one font size, in reading order.
    """

    text: str
    size: float
    height: float

    @property
    def letters(self) -> int:
        """
        Number of characters that are not white space.
        """
        return len("".join(self.text.split()))


def separate_footnotes(
    documents: list[Document], file_path: str, settings: dict[str, Any] | None = None
) -> list[Document]:
    """
    Give the footnotes of each page their own Document when ``footnote_detection`` is on.

    Args:
        documents: One Document per page.
        file_path: Path to the PDF.
        settings: Replacement for ``ingestion.pdf`` in the config.

    Returns:
        The Documents, with those for footnotes after their page and marked by ``region``.
    """
    if settings is None:
        settings = get_model_config().get("ingestion", {}).get("pdf") or {}
    if not settings.get("footnote_detection", False):
        return documents
    split = split_footnotes(file_path)
    parts: list[Document] = []
    for document in documents:
        if document.metadata["page"] not in split:
            parts.append(document)
            continue
        body, notes = split[document.metadata["page"]]
        metadata = {**document.metadata, "region": FOOTNOTE}
        parts += [replace(document, content=body), replace(document, content=notes, metadata=metadata)]
    return parts


def split_footnotes(file_path: str) -> dict[int, tuple[str, str]]:
    """
    Divide the pages that have footnotes.

    Args:
        file_path: Path to a PDF with a text layer.

    Returns:
        Main text and footnotes by page number, starting at 1. Together they have every character
        of the page. Pages without footnotes are left out.
    """
    pages = [_read_runs(page) for page in PdfReader(file_path).pages]
    sizes: Counter[float] = Counter()
    for run in (run for page in pages for run in page):
        sizes[round(run.size, 1)] += run.letters
    if not sizes:
        return {}
    body_size = sizes.most_common(1)[0][0]
    repeated = _find_repeated_lines(pages)
    split = {
        number: _split_page(runs, body_size, _footer_top(runs, repeated)) for number, runs in enumerate(pages, start=1)
    }
    return {number: parts for number, parts in split.items() if parts}


def label_region(text: str, metadata: dict[str, Any]) -> str:
    """
    Tell the model when a text is a footnote or an overview.

    Args:
        text: Text of a chunk.
        metadata: Metadata of the chunk.

    Returns:
        The text, for a footnote or an overview with a line before it.
    """
    if metadata.get("region") == OVERVIEW:
        return f"[Overview of the document, written by an AI. If a passage says otherwise, trust the passage.]\n{text}"
    if metadata.get("region") != FOOTNOTE:
        return text
    page = metadata.get("page")
    place = f" on page {page}" if page else ""
    return f"[Footnote{place}. It may be about another case or source than the main text.]\n{text}"


def _read_runs(page: PageObject) -> list[_Run]:
    """
    Read the text of a page with its sizes and positions.
    """
    runs: list[_Run] = []

    def visit(text: str, cm: list[float], tm: list[float], _font: Any, font_size: float) -> None:  # noqa: ANN401 - pypdf passes a font dictionary or None
        if text:
            across = tm[2] * cm[0] + tm[3] * cm[2]
            up = tm[2] * cm[1] + tm[3] * cm[3]
            height = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            runs.append(_Run(text, abs(font_size) * math.hypot(across, up), height))

    page.extract_text(visitor_text=visit)
    return runs


def _lines(runs: list[_Run]) -> dict[int, str]:
    """
    Join the text at each height, with numbers replaced, so footers of different pages compare equal.
    """
    lines: dict[int, str] = {}
    for run in runs:
        lines[round(run.height)] = lines.get(round(run.height), "") + run.text
    return {height: re.sub(r"\d+", "#", " ".join(text.split())) for height, text in lines.items()}


def _find_repeated_lines(pages: list[list[_Run]]) -> set[tuple[int, str]]:
    """
    Find lines that stand at the same height on many pages.
    """
    counts = Counter(line for page in pages for line in _lines(page).items() if line[1])
    needed = max(2, len(pages) * MIN_FOOTER_SHARE)
    return {line for line, count in counts.items() if count >= needed}


def _footer_top(runs: list[_Run], repeated: set[tuple[int, str]]) -> float:
    """
    Find the height of the footer: repeated lines with nothing else below them.
    """
    top = -math.inf
    for line in sorted(_lines(runs).items()):
        if line[1] and line not in repeated:
            break
        top = line[0] + 0.5
    return top


def _split_page(runs: list[_Run], body_size: float, footer_top: float) -> tuple[str, str] | None:
    """
    Divide one page.

    Returns:
        Main text with headers and footers, and footnotes, or None if the page has no clear footnotes.
    """
    small = SMALL_SHARE * body_size
    body = [run for run in runs if run.letters and run.size >= small and run.height > footer_top]
    if not body or sum(run.letters for run in body) < MIN_BODY_SHARE * sum(run.letters for run in runs):
        return None
    # Raised and lowered characters of the last body line are less than half a line away
    lowest = min(run.height for run in body) - body_size / 2
    is_note = [run.size < small and footer_top < run.height < lowest for run in runs]
    notes = "".join(run.text for run, note in zip(runs, is_note, strict=True) if note)
    if not _FOOTNOTE_START.search(notes):
        return None
    return "".join(run.text for run, note in zip(runs, is_note, strict=True) if not note), notes
