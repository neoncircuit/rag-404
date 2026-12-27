"""
BM25 sparse retriever and RRF fusion for hybrid search.

Provides keyword-based retrieval using BM25 (Best Matching 25) algorithm
and Reciprocal Rank Fusion (RRF) to combine dense and sparse retrieval results.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TYPE_CHECKING

from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult
from src.utils.logger import get_logger

if TYPE_CHECKING:
    from src.rag.vectorstore import ChromaVectorStore

logger = get_logger(__name__)


def fuse_rrf(
    dense_results: list[RetrievalResult],
    sparse_results: list[RetrievalResult],
    k: int = 60,
    dense_weight: float = 0.5,
    sparse_weight: float = 0.5,
    top_n: int | None = None,
) -> list[RetrievalResult]:
    """
    Fuse dense and sparse retrieval results using Reciprocal Rank Fusion.

    RRF formula: score(doc) = sum over retrievers of weight / (k + rank).
    No score normalization needed — RRF is rank-based, not score-based.

    Args:
        dense_results: Dense (semantic) retrieval results, pre-sorted by score.
        sparse_results: Sparse (BM25) retrieval results, pre-sorted by score.
        k: RRF constant. Higher k dampens the effect of individual rank
            positions. Standard value is 60.
        dense_weight: Weight for dense retriever contribution (0-1).
        sparse_weight: Weight for sparse retriever contribution (0-1).
        top_n: Number of results to return. None returns all.

    Returns:
        Fused and sorted list of RetrievalResult with RRF scores.
    """
    scores: dict[str, tuple[Chunk, float]] = {}

    for rank, result in enumerate(dense_results, start=1):
        cid = result.chunk.chunk_id
        rrf_score = dense_weight / (k + rank)
        if cid in scores:
            chunk, existing = scores[cid]
            scores[cid] = (chunk, existing + rrf_score)
        else:
            scores[cid] = (result.chunk, rrf_score)

    for rank, result in enumerate(sparse_results, start=1):
        cid = result.chunk.chunk_id
        rrf_score = sparse_weight / (k + rank)
        if cid in scores:
            chunk, existing = scores[cid]
            scores[cid] = (chunk, existing + rrf_score)
        else:
            scores[cid] = (result.chunk, rrf_score)

    fused = [RetrievalResult(chunk=chunk, score=score) for chunk, score in scores.values()]
    fused.sort(key=lambda r: r.score, reverse=True)

    if top_n is not None:
        return fused[:top_n]
    return fused


class BM25Retriever:
    """
    Sparse retrieval using the BM25 algorithm.

    Indexes document chunks and retrieves them using keyword matching
    with term frequency saturation and document length normalization.
    Complements dense (semantic) retrieval by excelling at exact
    matching of identifiers, names, and technical terms.
    """

    def __init__(self, vectorstore: ChromaVectorStore | None = None) -> None:
        """
        Initialize the BM25 retriever with an empty index.

        Args:
            vectorstore: Store whose current collection is followed when set.
        """
        self._vectorstore = vectorstore
        self._index_version: tuple[str, int, int] | None = None
        self._chunks: list[Chunk] = []
        self._tokenized_corpus: list[list[str]] = []
        self._bm25 = None

    def add_documents(self, chunks: list[Chunk]) -> None:
        """
        Add document chunks to the BM25 index.

        Rebuilds the BM25 index from all stored chunks plus the new ones.

        Args:
            chunks: List of Chunk objects to index.
        """
        self._chunks.extend(chunks)
        self._tokenized_corpus = [self._tokenize(c.content) for c in self._chunks]
        self._build_index()

    def _sync_with_store(self) -> None:
        """
        Rebuild the index from the current collection when it changed since the last build.
        """
        if self._vectorstore is None:
            return
        version = self._vectorstore.keyword_index_version
        if version == self._index_version:
            return
        self._chunks = self._vectorstore.get_index_chunks()
        self._tokenized_corpus = [self._tokenize(c.content) for c in self._chunks]
        self._build_index()
        self._index_version = version

    def _build_index(self) -> None:
        """
        Build the BM25 index from the current tokenized corpus.
        """
        if not self._tokenized_corpus:
            self._bm25 = None
            return

        from rank_bm25 import BM25Okapi

        self._bm25 = BM25Okapi(self._tokenized_corpus)
        logger.debug(f"BM25 index built with {len(self._chunks)} chunks")

    def retrieve(
        self,
        query: str,
        n_results: int = 5,
        keep: Callable[[Chunk], bool] | None = None,
    ) -> list[RetrievalResult]:
        """
        Retrieve chunks using BM25 keyword matching.

        Args:
            query: Search query string.
            n_results: Maximum number of results to return.
            keep: Says which chunks may be returned. All of them if None.

        Returns:
            List of RetrievalResult sorted by BM25 score descending.
        """
        self._sync_with_store()
        if not self._bm25 or not self._chunks:
            return []

        tokenized_query = self._tokenize(query)
        scores = self._bm25.get_scores(tokenized_query)

        max_score = max(scores) if len(scores) > 0 else 1.0
        min_score = min(scores) if len(scores) > 0 else 0.0
        score_range = max_score - min_score

        results = []
        for chunk, score in zip(self._chunks, scores, strict=True):
            if keep is not None and not keep(chunk):
                continue
            if score_range > 0:
                normalized = float((score - min_score) / score_range)
            else:
                normalized = 1.0 if max_score > 0 else 0.0
            results.append(RetrievalResult(chunk=chunk, score=normalized))

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:n_results]

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """
        Tokenize text for BM25 indexing.

        Simple tokenization with lowercasing and alphanumeric filtering.
        No external NLP dependencies needed.

        Args:
            text: Text to tokenize.

        Returns:
            List of lowercase alphanumeric tokens.
        """
        return re.findall(r"\w+", text.lower())
