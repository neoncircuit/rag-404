"""
Finds the passages for a question. Shared by ``query()`` and ``query_stream()``, so both find the same.
"""

from dataclasses import dataclass

from src.rag.bm25_retriever import BM25Retriever, fuse_rrf
from src.rag.chunker import Chunk
from src.rag.document_names import DocumentNames
from src.rag.document_types import TypeFilter
from src.rag.hyde import HyDETransformer
from src.rag.reranker import CrossEncoderReranker
from src.rag.retriever import RetrievalResult, Retriever


@dataclass(frozen=True)
class SearchSwitches:
    """
    Optional parts of one search. The names are also those in MLflow.
    """

    use_hyde: bool
    use_hybrid: bool
    use_reranking: bool


class PassageSearch:
    """
    Vector search, with a made-up answer (HyDE), keyword search and re-ranking if switched on.
    """

    def __init__(
        self,
        retriever: Retriever,
        keywords: BM25Retriever,
        hyde: HyDETransformer,
        reranker: CrossEncoderReranker,
        hybrid_config: dict,
        names: DocumentNames,
    ) -> None:
        """
        Keep the parts.

        Args:
            retriever: Vector search.
            keywords: Keyword search.
            hyde: Writes a made-up answer to search with.
            reranker: Sorts the candidates again.
            hybrid_config: Section ``advanced_rag.hybrid_search`` of the model config.
            names: Finds the documents that a question names.
        """
        self.retriever = retriever
        self.keywords = keywords
        self.hyde = hyde
        self.reranker = reranker
        self.names = names
        self.hybrid_enabled = hybrid_config.get("enabled", False)
        self._rrf_k = hybrid_config.get("rrf_k", 60)
        self._dense_weight = hybrid_config.get("dense_weight", 0.5)
        self._sparse_weight = hybrid_config.get("sparse_weight", 0.5)

    def switches(
        self, use_hyde: bool | None = None, use_hybrid: bool | None = None, use_reranking: bool | None = None
    ) -> SearchSwitches:
        """
        Decide which parts take part.

        Args:
            use_hyde, use_hybrid, use_reranking: Overrides. None uses the configuration.

        Returns:
            Switches for ``run()``.
        """
        return SearchSwitches(
            use_hyde=self.hyde.enabled if use_hyde is None else use_hyde,
            use_hybrid=self.hybrid_enabled if use_hybrid is None else use_hybrid,
            use_reranking=self.reranker.enabled if use_reranking is None else use_reranking,
        )

    def run(
        self,
        query: str,
        n_results: int,
        min_score: float,
        switches: SearchSwitches,
        document_types: list[str] | None = None,
    ) -> list[RetrievalResult]:
        """
        Search the open collection. Safety layer 2 still has to check the result.

        Args:
            query: Standalone search query.
            n_results: Most passages to return.
            min_score: Lowest score of the vector search (0-1).
            switches: Parts that take part.
            document_types: Search only documents of these types. None searches all.

        Returns:
            Passages, best first. Empty if nothing fits.
        """
        if document_types is not None and not document_types:
            return []
        types = TypeFilter(document_types) if document_types is not None else None
        named = self.names.find(query)

        def keep(chunk: Chunk) -> bool:
            return (types is None or types.matches(chunk)) and (not named or chunk.document_id in named)

        limits = [types.where if types else None, {"document_id": {"$in": named}} if named else None]
        rules = [rule for rule in limits if rule]
        where = {"$and": rules} if len(rules) > 1 else rules[0] if rules else None
        # A re-ranker needs more results than the answer, or it can only change their order
        pool = self.reranker.candidate_count(n_results) if switches.use_reranking else n_results
        results: list[RetrievalResult] = []
        # "When was X v Y decided?" leaves too little without the title, so the title is used if nothing fits
        for text in dict.fromkeys([self.names.search_text(query), query]):
            # Only the vector search uses the made-up answer; the others need the words of the question
            dense_query = self.hyde.transform(text) if switches.use_hyde else text
            results = self.retriever.retrieve_with_threshold(
                dense_query, min_score=min_score, max_results=pool, where_filter=where
            )
            if switches.use_hybrid:
                results = fuse_rrf(
                    dense_results=results,
                    sparse_results=self.keywords.retrieve(text, n_results=pool, keep=keep if types or named else None),
                    k=self._rrf_k,
                    dense_weight=self._dense_weight,
                    sparse_weight=self._sparse_weight,
                    top_n=pool,
                )
            if results:
                break
        if switches.use_reranking and results:
            results = self.reranker.rerank(text, results, top_n=n_results)
        return self._with_openings(query, results, named, n_results) if named else results

    def _with_openings(
        self, question: str, results: list[RetrievalResult], named: list[str], n_results: int
    ) -> list[RetrievalResult]:
        """
        Put the first passage of each named case last. The court, judge and lawyers often stand only there.

        Args:
            question: Question with the title.
            results: Passages found. Without any, there is no evidence and nothing is added.
            named: Ids of the named cases.
            n_results: Most passages to return.

        Returns:
            At most ``n_results`` passages. Those found keep at least one place.
        """
        found = {result.chunk.document_id for result in results if result.chunk.metadata.get("chunk_index") == 0}
        missing = [name for name in named if name not in found][: n_results - 1] if results else []
        openings = [
            opening
            for name in missing
            for opening in self.retriever.retrieve(
                question, n_results=1, where_filter={"$and": [{"document_id": name}, {"chunk_index": 0}]}
            )
        ]
        return [*results[: n_results - len(openings)], *openings]
