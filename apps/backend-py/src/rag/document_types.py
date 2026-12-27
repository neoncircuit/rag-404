"""
Suggests what kind of document a text is, such as a judgment or a study.

A type is only a label for sorting. It protects nothing.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import replace

from config import get_model_config, get_prompt_config
from src.llm.base import LocalLLMBase
from src.rag.chunker import Chunk
from src.rag.ingestion import Document
from src.rag.vectorstore import ChromaVectorStore
from src.utils.logger import get_logger

logger = get_logger(__name__)

UNKNOWN = "unknown"
MAX_REPLY_TOKENS = 12
TYPE, CHOSEN_BY = "document_type", "document_type_by"  # Metadata of every chunk


def type_names(config: dict | None = None) -> list[str]:
    """
    List the types a document can have.

    Args:
        config: Section ``document_types``. Loaded from model_config if None.

    Returns:
        Names in the configured order, with ``unknown`` last.
    """
    section = get_model_config().get("document_types", {}) if config is None else config
    return [*section.get("types", {}), UNKNOWN]


class TypeFilter:
    """
    Limits a search to documents of chosen types.

    Documents without a stored type count as ``unknown``, and so do types that are no longer on the list.
    """

    def __init__(self, chosen: Sequence[str]) -> None:
        """
        Prepare the filter.

        Args:
            chosen: Names from ``type_names()``. Nothing matches an empty list.
        """
        self.chosen = tuple(chosen)
        self._names = type_names()

    @property
    def where(self) -> dict | None:
        """
        The filter for the vector store, or None if every type is chosen.
        """
        if UNKNOWN not in self.chosen:
            return {TYPE: {"$in": list(self.chosen)}}
        # Also matches documents that have no such metadata
        others = [name for name in self._names if name not in self.chosen]
        return {TYPE: {"$nin": others}} if others else None

    def matches(self, chunk: Chunk) -> bool:
        """
        Apply the same rule to one chunk, for the keyword search.
        """
        name = chunk.metadata.get(TYPE)
        return (name if name in self._names else UNKNOWN) in self.chosen


def opening_text(contents: Iterable[str], limit: int) -> str:
    """
    Join the pages of a document until there is enough text.

    Args:
        contents: Text of each page, in order.
        limit: Most characters to return.

    Returns:
        Start of the document.
    """
    return "\n\n".join(text.strip() for text in contents if text.strip())[:limit]


def correct_type(store: ChromaVectorStore, document_id: str, name: str) -> bool:
    """
    Store the type a user chose. It stays when the same file is added again.

    Args:
        store: Store with the document.
        document_id: Document to change.
        name: One of ``type_names()``.

    Returns:
        False if the document is not stored.
    """
    return store.update_document_metadata(document_id, {TYPE: name, CHOSEN_BY: "user"}) > 0


class DocumentTyper:
    """
    Asks the local model for a type and accepts only a word from the list.
    """

    def __init__(self, llm: LocalLLMBase, config: dict | None = None, prompt_config: dict | None = None) -> None:
        """
        Prepare the prompt.

        Args:
            llm: Model that reads the document.
            config: Section ``document_types``. Loaded from model_config if None.
            prompt_config: Prompt templates. Loaded from prompt_templates if None.
        """
        self._llm = llm
        self._config = get_model_config().get("document_types", {}) if config is None else config
        self._template = (prompt_config or get_prompt_config())["document_type"]
        self._names = type_names(self._config)

    @property
    def enabled(self) -> bool:
        """
        Whether a type is suggested when a document is added.
        """
        return bool(self._config.get("suggest", False))

    def suggest(self, *contents: str) -> str:
        """
        Suggest a type from the start of a document.

        Args:
            *contents: Text of each page, already checked by layer 1.

        Returns:
            Name from the list. ``unknown`` if the model fails or answers anything else.
        """
        text = opening_text(contents, self._config.get("characters", 2000))
        if not text:
            return UNKNOWN
        types = "\n".join(f"- {name}: {meaning}" for name, meaning in self._config.get("types", {}).items())
        try:
            reply = self._llm.generate(
                self._template.format(types=types, text=text), max_tokens=MAX_REPLY_TOKENS, temperature=0.0
            )
        except Exception as err:
            # The type of the error only, because its text may quote the document
            logger.warning("No document type suggested: %s", type(err).__name__)
            return UNKNOWN
        return self._read(reply)

    def label(self, documents: list[Document], chunks: list[Chunk], store: ChromaVectorStore) -> list[Chunk]:
        """
        Give every chunk the type of its document. Call it before an earlier copy is deleted.

        A type chosen by the user is kept. Without a suggestion, so is any other earlier type.

        Args:
            documents: Pages of the documents, already checked by layer 1.
            chunks: Chunks to store.
            store: Store that may hold an earlier copy.

        Returns:
            Chunks with the type in their metadata, if there is one.
        """
        labels: dict[str, dict] = {}
        for document_id in {chunk.document_id for chunk in chunks}:
            stored = store.document_metadata(document_id)
            if self.enabled and stored.get(CHOSEN_BY) != "user":
                pages = [page.content for page in documents if page.document_id == document_id]
                labels[document_id] = {TYPE: self.suggest(*pages), CHOSEN_BY: "model"}
            else:
                labels[document_id] = {key: stored[key] for key in (TYPE, CHOSEN_BY) if key in stored}
        return [replace(chunk, metadata={**chunk.metadata, **labels[chunk.document_id]}) for chunk in chunks]

    def _read(self, reply: str) -> str:
        """
        Take the type from the first line of a reply.
        """
        first = reply.strip().split("\n", 1)[0]
        name = re.sub(r"[\s_]+", "_", re.sub(r"[^\w\s]", " ", first).strip()).lower()
        return name if name in self._names else UNKNOWN
