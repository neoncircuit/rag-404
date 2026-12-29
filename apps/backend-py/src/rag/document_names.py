"""
Finds the court cases that a question names, so the search looks only there.
"""

import re
from dataclasses import dataclass
from pathlib import PurePath

from config import get_model_config
from src.rag.chunker import Chunk
from src.rag.vectorstore import ChromaVectorStore

# A judgment names itself at the start: "Tan Ah Kow v Lim Bee Hoon [2006] SGHC 9"
OPENING_CHARACTERS = 1500
MIN_SEARCH_WORDS = 3
JOINING = frozenset({"a", "al", "and", "another", "anor", "bin", "binte", "bte", "d", "l", "o", "of", "ors"}) | {
    *("others", "s", "the", "v")
}
# These parties are in many cases, so they do not name one
SHARED_PARTIES = frozenset({"public prosecutor", "pp", "attorney general", "republic of singapore", "regina"})

_NAME = r"[A-Z][\w'’/-]*"
_PARTY = rf"{_NAME}(?:\s+(?:(?:bin|binte|bte|and|of|the|s/o|d/o|a/l|&)\s+)*{_NAME})*"
_CITATION = r"\[?\b((?:19|20)\d\d)\]?\s+([A-Za-z]{2,6}(?:\([A-Za-z]\))?)\s+(\d{1,5})\b"
OWN_TITLE = re.compile(rf"({_PARTY})\s+v\s+({_PARTY})\s*(?=\[)" + _CITATION)
CITATION = re.compile(_CITATION)
REFERENCE = re.compile(
    rf"(?:\b[Ii]n\s+)?(?:\bthe\s+case\s+of\s+)?(?:{_PARTY}\s+v\.?\s+{_PARTY}(?:\s*{_CITATION})?|{_CITATION})\s*[:,]?"
)
WORD = re.compile(r"[^\W_]+")


@dataclass(frozen=True)
class DocumentName:
    """
    What a question may call one document.
    """

    document_id: str
    citation: tuple[str, ...] | None
    parties: tuple[frozenset[str], ...]

    def is_in(self, text: str) -> bool:
        """
        Whether the text names this document by citation or by a party.
        """
        if self.citation and self.citation in {_citation(found) for found in CITATION.finditer(text)}:
            return True
        return any(_names_party(text, party) for party in self.parties)


class DocumentNames:
    """
    Knows the names of the documents in the open collection. No model is asked, so the same question
    always gives the same result. The names are only compared and never shown to the model.

    Only court cases have a name here. Acts and other files do not: a question may name an act although a
    judgment about it has the answer, and "the appendix operation" may not mean ``appendix_operation.txt``.
    """

    def __init__(self, store: ChromaVectorStore, config: dict | None = None) -> None:
        """
        Read the setting.

        Args:
            store: Store with the documents.
            config: ``advanced_rag.named_documents``. Loaded from model_config if None.
        """
        if config is None:
            config = get_model_config().get("advanced_rag", {}).get("named_documents", {})
        self._store = store
        self._enabled = bool(config.get("enabled", False))
        self._known: tuple[tuple[str, int, int], list[DocumentName]] | None = None

    def find(self, question: str) -> list[str]:
        """
        Find the documents that a question names.

        Args:
            question: Standalone question.

        Returns:
            Their ids. Empty if it names none, or if this is off.
        """
        return [name.document_id for name in self._names() if name.is_in(question)] if self._enabled else []

    def search_text(self, question: str) -> str:
        """
        Take the title of the case out of a question. The title only leads to the first page, which repeats it.

        Args:
            question: Standalone question.

        Returns:
            Shorter question, or the same one if it names several documents or if too little would be left.
        """
        found = [name for name in self._names() if name.is_in(question)] if self._enabled else []
        if len(found) != 1:
            return question
        text = REFERENCE.sub(lambda match: " " if found[0].is_in(match.group()) else match.group(), question)
        text = re.sub(r"\s+([?.!,])", r"\1", " ".join(text.split())).strip(" ,:")
        return text if len(WORD.findall(text)) >= MIN_SEARCH_WORDS else question

    def _names(self) -> list[DocumentName]:
        """
        Read the names again only if the collection changed.
        """
        version = self._store.keyword_index_version
        if self._known is None or self._known[0] != version:
            documents: dict[str, list[Chunk]] = {}
            for chunk in self._store.get_index_chunks():
                documents.setdefault(chunk.document_id, []).append(chunk)
            self._known = (version, [_read_name(chunks) for chunks in documents.values()])
        return self._known[1]


def _read_name(chunks: list[Chunk]) -> DocumentName:
    """
    Read the names from the start of a document. A citation may also be its file name.
    """
    opening = ""
    for chunk in chunks:
        if len(opening) >= OPENING_CHARACTERS:
            break
        opening += f" {chunk.content}"
    title = OWN_TITLE.search(" ".join(opening.split())[:OPENING_CHARACTERS])
    parties = [_party_words(title.group(side)) for side in (1, 2)] if title else []
    stem = PurePath(str(chunks[0].metadata.get("filename", ""))).stem
    in_file = CITATION.fullmatch(stem.strip())
    return DocumentName(
        document_id=chunks[0].document_id,
        citation=_citation(title, 3) if title else _citation(in_file) if in_file else None,
        parties=tuple(words for words in parties if len(words) > 1),
    )


def _citation(found: re.Match[str], first: int = 1) -> tuple[str, ...]:
    """
    Bring a citation into one form, whatever its brackets and capitals.
    """
    return tuple(found.group(first + part).casefold() for part in range(3))


def _party_words(party: str) -> frozenset[str]:
    """
    Words that name a party. Empty for a party of many cases.
    """
    words = [found.group().casefold() for found in WORD.finditer(party)]
    return frozenset() if " ".join(words) in SHARED_PARTIES else frozenset(words) - JOINING


def _names_party(text: str, party: frozenset[str]) -> bool:
    """
    Whether a text has the name of a party: all of it, or at least two words of it as a name of its own.

    "Anthony Ler" and "Mimi Wong" are enough for "Anthony Ler Wee Teang" and "Wong Mimi", but
    "Tan Chor Yong" is not "Tan Chor Jin".
    """
    words = list(WORD.finditer(re.sub(r"['’]s\b", "  ", text)))
    at = 0
    while at < len(words):
        end = at
        while end < len(words) and words[end].group().casefold() in party | JOINING:
            end += 1
        run = [word for word in words[at:end] if word.group().casefold() in party]
        found = {word.group().casefold() for word in run}
        if found == party:
            return True
        if len(found) > 1 and all(word.group()[0].isupper() for word in run):
            before = at > 1 and _touches(text, words[at - 1], words[at])
            after = end < len(words) and _touches(text, words[end - 1], words[end])
            if not before and not after:
                return True
        at = max(end, at + 1)
    return False


def _touches(text: str, left: re.Match[str], right: re.Match[str]) -> bool:
    """
    Whether two words next to each other look like parts of one name.
    """
    both_names = left.group()[0].isupper() and right.group()[0].isupper()
    return both_names and not text[left.end() : right.start()].strip()
