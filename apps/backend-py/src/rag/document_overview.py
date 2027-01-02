"""
Overview of a document (who, what, when), written once by the local model and given to it with every question.

A passage often says "the defendant" without the name, so a question about a person finds too little.
"""

import hashlib
import re
from dataclasses import replace

from config import get_model_config, get_prompt_config
from src.llm.base import LocalLLMBase
from src.rag.chunker import Chunk
from src.rag.citation_check import drop_unsupported
from src.rag.context_assembler import ContextAssembler
from src.rag.pdf_regions import OVERVIEW
from src.rag.retrieval_filter import RetrievalSecurityFilter
from src.rag.retriever import RetrievalResult
from src.rag.summary_sections import BYTES_PER_TOKEN, split_chunks, start_and_end
from src.rag.vectorstore import ChromaVectorStore
from src.utils.logger import get_logger

logger = get_logger(__name__)

TEXT, WRITTEN_WITH = "overview", "overview_written_with"  # Metadata of the first chunk of a document
PROMPT_TOKENS = 600  # Room for the instructions around the text
OUTCOME_TOKENS = 150
OUTCOME_START_SHARE = 0.3  # A decision mostly stands at the end, but an article names it at the start
SHORTEST_QUOTE = 20  # Letters. A shorter text could be anywhere in the document
KEPT_METADATA = ("filename", "source", "file_type")


def _letters(text: str) -> str:
    """
    Reduce a text to its letters and digits, so line breaks and quotation marks make no difference.
    """
    return "".join(re.findall(r"[^\W_]+", text.casefold()))


def is_quote(sentence: str, document: str) -> bool:
    """
    Check that a sentence stands in the document word for word. The model once made up what a judge had found.

    Args:
        sentence: Text of the model.
        document: Text of the document.

    Returns:
        Whether it is a quotation.
    """
    letters = _letters(sentence)
    return len(letters) >= SHORTEST_QUOTE and letters in _letters(document)


class DocumentOverviews:
    """
    Writes, stores and adds overviews. They are as untrusted as their document, and no evidence by themselves.
    """

    def __init__(
        self,
        llm: LocalLLMBase,
        store: ChromaVectorStore,
        retrieval_filter: RetrievalSecurityFilter,
        config: dict | None = None,
        prompts: dict | None = None,
        assembler: ContextAssembler | None = None,
    ) -> None:
        """
        Read the setting and the prompt.

        Args:
            llm: Model that writes the overview.
            store: Store with the documents.
            retrieval_filter: Security layer 2.
            config: ``advanced_rag.document_overview``. Loaded from model_config if None.
            prompts: Loaded from prompt_templates if None.
            assembler: Security layer 3. Created if None.
        """
        if config is None:
            config = get_model_config().get("advanced_rag", {}).get("document_overview", {})
        self._llm = llm
        self._store = store
        self._filter = retrieval_filter
        self._assembler = assembler or ContextAssembler()
        prompts = prompts or get_prompt_config()
        self._template, self._outcome_template = prompts["document_overview"], prompts["document_outcome"]
        self.enabled = bool(config.get("enabled", False))
        self._max_tokens = int(config.get("max_tokens", 400))
        self._max_documents = int(config.get("max_documents", 2))

    def label(self, chunks: list[Chunk]) -> list[Chunk]:
        """
        Give the first chunk of every document its overview. Call it before an earlier copy is deleted.

        Args:
            chunks: Chunks to store, already checked by layer 1.

        Returns:
            The chunks. Unchanged if this is off or the model wrote nothing.
        """
        if not self.enabled:
            return chunks
        labels: dict[str, dict[str, str]] = {}
        for document_id in dict.fromkeys(chunk.document_id for chunk in chunks):
            own = [chunk for chunk in chunks if chunk.document_id == document_id]
            text = self._stored(document_id) or self._write(own)
            if text:
                labels[own[0].chunk_id] = {TEXT: text, WRITTEN_WITH: self._version()}
        return [replace(chunk, metadata={**chunk.metadata, **labels.get(chunk.chunk_id, {})}) for chunk in chunks]

    def add(self, results: list[RetrievalResult]) -> list[RetrievalResult]:
        """
        Put the overviews of the best documents after the passages.

        Args:
            results: Passages after layer 2, best first. Without any there is no evidence, so nothing is added.

        Returns:
            Passages and overviews, in the order the model sees them.
        """
        if not self.enabled:
            return results
        found = []
        for document_id in list(dict.fromkeys(result.chunk.document_id for result in results))[: self._max_documents]:
            chunks = self._store.get_index_chunks(document_id)
            metadata = chunks[0].metadata if chunks else {}
            # Checked here and not when it is written, so overviews stored earlier are corrected too
            text = drop_unsupported(metadata.get(TEXT, ""), "\n".join(chunk.content for chunk in chunks))
            if text.strip():
                kept = {key: metadata[key] for key in KEPT_METADATA if key in metadata}
                chunk = Chunk(content=text, metadata={**kept, "region": OVERVIEW}, document_id=document_id)
                found.append(RetrievalResult(chunk=chunk, score=0.0))
        return [*results, *self._filter.filter_results(found)]

    def _stored(self, document_id: str) -> str:
        """
        Read the overview of an earlier copy. Empty if it was written by another model or with other wording.
        """
        first = self._store.get_index_chunks(document_id)[:1]
        metadata = first[0].metadata if first else {}
        return metadata.get(TEXT, "") if metadata.get(WRITTEN_WITH) == self._version() else ""

    def _version(self) -> str:
        """
        Name everything that changes the overview of the same document.
        """
        parts = f"{self._llm.model_name}\n{self._max_tokens}\n{self._template}\n{self._outcome_template}"
        return hashlib.sha256(parts.encode()).hexdigest()[:12]

    def _write(self, chunks: list[Chunk]) -> str:
        """
        Let the model write the overview from the start and the end of the document, through layers 2 and 3.

        Returns:
            The overview. Empty if the model failed: the document can be used without one.
        """
        limit = max(1, (self._llm.context_size - self._max_tokens - PROMPT_TOKENS) * BYTES_PER_TOKEN)
        parts = split_chunks(chunks, max(1, limit // 4))
        texts = [part.chunk.content for part in self._filter.filter_results(parts, max_chunks=len(parts))]
        if not texts:
            return ""
        overview = self._ask(self._template, start_and_end(texts, limit), self._max_tokens)
        if not overview:
            return ""
        outcome = self._ask(
            self._outcome_template, start_and_end(texts, limit, OUTCOME_START_SHARE), OUTCOME_TOKENS
        ).strip('"\u201c\u201d ')
        if not is_quote(outcome, "\n".join(texts)):
            return overview
        return f'{overview}\n\nOutcome, in the words of the document: "{outcome}"'

    def _ask(self, template: str, excerpt: str, max_tokens: int) -> str:
        """
        Ask the model about an excerpt, hardened by layer 3.

        Returns:
            Its reply. Empty if it failed.
        """
        if self._assembler.enabled:
            excerpt = self._assembler.wrap_context(excerpt)
        prompt = template.format(text=excerpt)
        if self._assembler.enabled:
            prompt = self._assembler.harden_system_prompt(prompt)
        try:
            return self._llm.generate(prompt, max_tokens=max_tokens, temperature=0.0).strip()
        except Exception as err:
            # The type of the error only, because its text may quote the document
            logger.warning("No overview written: %s", type(err).__name__)
            return ""
