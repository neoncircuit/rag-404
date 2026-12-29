"""
Tells the model which document each passage comes from, so facts of different documents are not mixed up.
"""

from collections import Counter
from collections.abc import Sequence

from config import get_model_config, get_prompt_config
from src.rag.document_names import DocumentNames
from src.rag.retrieval_filter import RetrievalSecurityFilter
from src.rag.retriever import RetrievalResult
from src.rag.vectorstore import ChromaVectorStore


class DocumentMarks:
    """
    Marks passages with the first words of their document. File names are not used, because answers repeated
    them and no safety layer checks them (``p2-source-name``).
    """

    def __init__(
        self,
        store: ChromaVectorStore,
        retrieval_filter: RetrievalSecurityFilter,
        config: dict | None = None,
        rule: str | None = None,
        document_names: DocumentNames | None = None,
    ) -> None:
        """
        Read the setting and the rule.

        Args:
            store: Store with the documents.
            retrieval_filter: Layer 2. The first words are document text like any passage.
            config: ``advanced_rag.document_marks``. Loaded from model_config if None.
            rule: Text for the model with ``{count}``. Loaded from prompt_templates if None.
            document_names: Finds the documents that a question names. None finds none.
        """
        if config is None:
            config = get_model_config().get("advanced_rag", {}).get("document_marks", {})
        self._store = store
        self._filter = retrieval_filter
        self._document_names = document_names
        self._enabled = bool(config.get("enabled", False))
        self._characters = int(config.get("characters", 150))
        self._rule = rule if rule is not None else get_prompt_config().get("document_marks", "")

    def names(self, results: Sequence[RetrievalResult], question: str = "") -> list[str] | None:
        """
        Describe the document of every passage.

        Args:
            results: Passages in the order the model sees them.
            question: Standalone question. If it names a document, one document is marked as well, or the
                model does not know that the passages are from the case in the question.

        Returns:
            One description for each passage, or None if marks are off or not needed.
        """
        documents = list(dict.fromkeys(result.chunk.document_id for result in results))
        if not self._enabled or not documents:
            return None
        if len(documents) < 2 and not (self._document_names and self._document_names.find(question)):
            return None
        openings = [self._opening(document) for document in documents]
        same = Counter(openings)
        names = {}
        for number, (document, opening) in enumerate(zip(documents, openings, strict=True), start=1):
            # Forms and letterheads begin alike. They must not look like one document
            extra = f", document {number}" if same[opening] > 1 else ""
            names[document] = f'(from the document that begins "{opening}"{extra})'
        return [names[result.chunk.document_id] for result in results]

    def add_rule(self, context: str, names: list[str] | None) -> str:
        """
        Put the rule after the finished context.

        Args:
            context: Context, already wrapped as untrusted text.
            names: Result of ``names()``.

        Returns:
            Context with the rule, or unchanged if there is nothing to keep apart.
        """
        if names is None or len(set(names)) < 2:
            return context
        return f"{context}\n\n{self._rule.strip().format(count=len(set(names)))}"

    def _opening(self, document_id: str) -> str:
        """
        Read the first words of a document. Empty if layer 2 drops them.
        """
        first = self._store.get_index_chunks(document_id)[:1]
        kept = self._filter.filter_results([RetrievalResult(chunk, 1.0) for chunk in first])
        text = " ".join(result.chunk.content for result in kept).replace('"', "'")
        return " ".join(text.split())[: self._characters].strip()
