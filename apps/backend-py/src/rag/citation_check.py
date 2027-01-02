"""
Leaves out citations and years of decision that the model made up. Its prompts show an example, and for a
judgment without a citation it once invented one like it.
"""

import re

# A capitalised part of a law report's name: "SGHC", "S.L.R.(R)", "All", "ER"
_WORD = r"[A-Z(][A-Za-z.&'’()]*"
# Year in brackets, volume if there is one, law report, number: "[1993] 3 SLR 317"
_CITATION = re.compile(rf"[\[(]\s*(?:18|19|20)\d\d\s*[\])]\s*(?:\d{{1,3}}\s+)?{_WORD}(?:\s+{_WORD}){{0,4}}\s*\d+")
_DECISION_YEAR = re.compile(r"\W*year of (?:the )?decision\b", re.IGNORECASE)
_YEAR = re.compile(r"(?<!\d)(?:18|19|20)\d\d(?!\d)")
_NUMBER_OR_LETTER = re.compile(r"\d+|[^\W\d_]")


def drop_unsupported(text: str, document: str) -> str:
    """
    Leave out the lines with a citation, or with a year of decision, that does not stand in the document.

    Args:
        text: Text of the model.
        document: Whole text of the document.

    Returns:
        The other lines, unchanged. Empty if none is left.
    """
    return "\n".join(line for line in text.split("\n") if all(_stands_in(claim, document) for claim in _claims(line)))


def _claims(line: str) -> list[str]:
    """
    Find what must stand in the document. Nothing in most lines.
    """
    years = _YEAR.findall(line) if _DECISION_YEAR.match(line) else []
    return [*_CITATION.findall(line), *years]


def _stands_in(claim: str, document: str) -> bool:
    """
    Look for the same letters and whole numbers in the same order. Spaces, line breaks, brackets and dots
    between them make no difference, except that two numbers must be apart.
    """
    parts = _NUMBER_OR_LETTER.findall(claim)
    pattern = parts[0]
    for before, part in zip(parts, parts[1:], strict=False):
        pattern += (r"[\W_]+" if before.isdigit() and part.isdigit() else r"[\W_]*") + part
    return re.search(rf"(?<!\d){pattern}(?!\d)", document, re.IGNORECASE) is not None
