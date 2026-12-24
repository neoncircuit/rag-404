"""
Cross-encoder reranker for retrieval result refinement.

Re-scores bi-encoder retrieval results using a cross-encoder model that
jointly evaluates (query, document) pairs, producing more accurate
relevance scores than bi-encoder cosine similarity alone.
"""

from config import get_model_config, resolve_path
from src.rag.retriever import RetrievalResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CrossEncoderReranker:
    """
    Re-ranks retrieval results using a cross-encoder model.

    The cross-encoder takes (query, document) pairs and produces a relevance
    score that captures query-document interaction, improving on bi-encoder
    similarity which scores each independently.
    """

    def __init__(
        self,
        config: dict | None = None,
    ) -> None:
        """
        Initialize the cross-encoder reranker.

        The model is lazy-loaded on first use to avoid startup delay
        when reranking is disabled.

        Args:
            config: Reranker config dict. Loaded from model_config if None.
        """
        model_cfg = get_model_config()
        self._config = config or model_cfg.get("advanced_rag", {}).get("reranker", {})
        self._enabled = self._config.get("enabled", False)
        self._model_name = self._config.get("model", "cross-encoder/ms-marco-MiniLM-L-6-v2")
        self._max_candidates = self._config.get("max_candidates", 20)
        self._cache_dir = str(resolve_path(self._config.get("model_cache_dir", "models/reranker/")))
        self._model = None

    def _load_model(self) -> None:
        """
        Lazily load the cross-encoder model on first use.

        Sets self._model to the loaded CrossEncoder, or None on failure.
        """
        if self._model is not None:
            return

        try:
            from sentence_transformers import CrossEncoder

            # Without local_files_only, every load asks huggingface.co about the model
            try:
                self._model = CrossEncoder(self._model_name, cache_folder=self._cache_dir, local_files_only=True)
            except OSError:
                logger.info(f"Reranker not cached locally, downloading: {self._model_name}")
                self._model = CrossEncoder(self._model_name, cache_folder=self._cache_dir)
            logger.info(f"Loaded cross-encoder reranker: {self._model_name}")
        except Exception as e:
            logger.warning(f"Failed to load cross-encoder model: {e}")
            self._model = None

    def ensure_loaded(self) -> bool:
        """
        Load the model now instead of on first use.

        Returns:
            True if the model is ready, False if rerank() would be a no-op.
        """
        self._load_model()
        return self._model is not None

    @property
    def enabled(self) -> bool:
        """
        Check whether reranking is enabled.

        Returns:
            True if reranking is configured to be active.
        """
        return self._enabled

    def candidate_count(self, wanted: int) -> int:
        """
        Say how many results to search for, so the re-ranker has a choice.

        Args:
            wanted: Number of results to keep after re-ranking.

        Returns:
            ``max_candidates``, but never less than ``wanted``.
        """
        return max(self._max_candidates, wanted)

    def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_n: int | None = None,
    ) -> list[RetrievalResult]:
        """
        Re-rank retrieval results using the cross-encoder model.

        Scores each (query, chunk) pair with the cross-encoder, sorts by
        the new score descending, and returns the top_n results with
        updated scores.

        If the model fails to load, returns the first top_n results in their
        original order. The caller (pipeline) is responsible for checking
        whether reranking is enabled, so its use_reranking override works.

        Args:
            query: The search query string.
            results: Bi-encoder retrieval results to re-rank.
            top_n: Number of results to return after re-ranking.
                Defaults to len(results) if None.

        Returns:
            Re-ranked list of RetrievalResult with updated scores.
        """
        if not results:
            return results

        self._load_model()

        if self._model is None:
            return results[:top_n]

        # Limit candidates to avoid scoring too many pairs
        candidates = results[: self.candidate_count(top_n or 0)]

        pairs = [(query, r.chunk.content) for r in candidates]
        scores = self._model.predict(pairs)

        # Build new results with cross-encoder scores, sorted descending
        scored = []
        for result, score in zip(candidates, scores, strict=True):
            scored.append(RetrievalResult(chunk=result.chunk, score=float(score)))
        scored.sort(key=lambda r: r.score, reverse=True)

        n = top_n or len(scored)
        return scored[:n]
