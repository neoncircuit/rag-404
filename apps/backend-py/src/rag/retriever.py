"""
Retrieval logic: search vector store and format context for the LLM.
"""

from dataclasses import dataclass

import numpy as np

from src.llm.embedding_client import LocalEmbeddingClient
from src.rag.chunker import Chunk
from src.rag.pdf_regions import label_region
from src.rag.vectorstore import ChromaVectorStore
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RetrievalResult:
    """
    A single retrieval result with the chunk and its similarity score.
    """

    chunk: Chunk
    score: float = 0.0


class Retriever:
    """
    Search a vector store and return relevant document chunks.

    Supports similarity search, MMR (Maximal Marginal Relevance),
    and score-threshold filtering.
    """

    def __init__(
        self,
        vectorstore: ChromaVectorStore,
        embedding_client: LocalEmbeddingClient,
    ) -> None:
        """
        Initialize the retriever.

        Args:
            vectorstore: A ChromaVectorStore instance to query for similar documents.
            embedding_client: A LocalEmbeddingClient instance used to embed queries.
        """
        self._vectorstore = vectorstore
        self._embedding_client = embedding_client

    def retrieve(
        self,
        query: str,
        n_results: int = 5,
        where_filter: dict | None = None,
    ) -> list[RetrievalResult]:
        """
        Basic similarity search.

        Args:
            query: Search query text.
            n_results: Number of results to return.
            where_filter: Optional ChromaDB metadata filter.

        Returns:
            List of RetrievalResults ranked by similarity.
        """
        query_embedding = self._embedding_client.embed_query(query)

        results = self._vectorstore.query(
            query_embedding=query_embedding,
            n_results=n_results,
            where_filter=where_filter,
        )

        retrieval_results = []
        for doc, score, metadata in zip(
            results.get("documents", []),
            results.get("distances", []),
            results.get("metadatas", []),
            strict=True,
        ):
            chunk = Chunk(
                content=doc,
                metadata=metadata,
                document_id=metadata.get("document_id", ""),
                chunk_id=metadata.get("chunk_id", ""),
            )
            # ChromaDB returns distances; convert to similarity
            similarity = 1.0 - score if score <= 1.0 else 1.0 / (1.0 + score)
            retrieval_results.append(RetrievalResult(chunk=chunk, score=similarity))

        logger.debug(f"Retrieved {len(retrieval_results)} results for query: {query[:50]}...")
        return retrieval_results

    def retrieve_with_threshold(
        self,
        query: str,
        min_score: float = 0.3,
        max_results: int = 10,
        where_filter: dict | None = None,
    ) -> list[RetrievalResult]:
        """
        Retrieve results above a minimum similarity score.

        Args:
            query: Search query text.
            min_score: Minimum similarity score (0-1).
            max_results: Maximum results to return.
            where_filter: Optional metadata filter.

        Returns:
            Filtered list of RetrievalResults.
        """
        results = self.retrieve(query, n_results=max_results, where_filter=where_filter)
        filtered = [r for r in results if r.score >= min_score]
        logger.debug(f"Threshold filter: {len(results)} -> {len(filtered)} results (min_score={min_score})")
        return filtered

    def retrieve_with_mmr(
        self,
        query: str,
        n_results: int = 5,
        diversity: float = 0.3,
        n_candidates: int = 20,
        where_filter: dict | None = None,
    ) -> list[RetrievalResult]:
        """
        Retrieve diverse results using Maximal Marginal Relevance.

        MMR balances relevance to the query with diversity among results,
        reducing redundant passages.

        Args:
            query: Search query text.
            n_results: Number of final results.
            diversity: Weight for diversity vs relevance (0=pure relevance, 1=pure diversity).
            n_candidates: Number of candidates to consider.
            where_filter: Optional metadata filter.

        Returns:
            List of diverse RetrievalResults.
        """
        # Get more candidates than needed
        candidates = self.retrieve(query, n_results=n_candidates, where_filter=where_filter)

        if len(candidates) <= n_results:
            return candidates

        # Get embeddings for MMR computation
        candidate_texts = [c.chunk.content for c in candidates]
        candidate_embeddings = self._embedding_client.embed_documents(candidate_texts)
        query_embedding = self._embedding_client.embed_query(query)

        # MMR selection
        selected_indices = []
        remaining = list(range(len(candidates)))

        for _ in range(min(n_results, len(candidates))):
            best_idx = None
            best_score = -float("inf")

            for idx in remaining:
                # Relevance to query
                relevance = self._cosine_similarity(query_embedding, candidate_embeddings[idx])

                # Max similarity to already selected
                if selected_indices:
                    redundancy = max(
                        self._cosine_similarity(
                            candidate_embeddings[idx],
                            candidate_embeddings[sel_idx],
                        )
                        for sel_idx in selected_indices
                    )
                else:
                    redundancy = 0.0

                # MMR score
                mmr_score = (1 - diversity) * relevance - diversity * redundancy

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = idx

            if best_idx is not None:
                selected_indices.append(best_idx)
                remaining.remove(best_idx)

        results = [candidates[i] for i in selected_indices]
        logger.debug(f"MMR: selected {len(results)} diverse results from {len(candidates)} candidates")
        return results

    @staticmethod
    def format_context(
        results: list[RetrievalResult],
        max_chars: int | None = None,
        numbered: bool = False,
        names: list[str] | None = None,
    ) -> str:
        """
        Format retrieval results into a context string for the LLM.

        Args:
            results: List of retrieval results.
            max_chars: Maximum characters for the combined context.
            numbered: Whether to number each source. File names are left out: answers repeated the
                paths of uploads, and no safety layer checks a name for orders to the model.
            names: Name of the document of each result, see ``DocumentMarks``. None leaves them out.

        Returns:
            Formatted context string.
        """
        parts = []
        total_chars = 0

        for i, result in enumerate(results):
            content = label_region(result.chunk.content.strip(), result.chunk.metadata)

            if max_chars and total_chars + len(content) > max_chars:
                # Truncate last chunk to fit
                remaining = max_chars - total_chars
                if remaining > 50:
                    content = content[:remaining] + "..."
                else:
                    break

            head = " ".join([*([f"[{i + 1}]"] if numbered else []), *([names[i]] if names else [])])
            parts.append(f"{head}\n{content}" if head else content)

            total_chars += len(content)

        return "\n\n---\n\n".join(parts)

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """
        Compute cosine similarity between two vectors.

        Args:
            a: First vector.
            b: Second vector.

        Returns:
            Cosine similarity score as a float.
        """
        a_arr = np.array(a)
        b_arr = np.array(b)
        dot = np.dot(a_arr, b_arr)
        norm_a = np.linalg.norm(a_arr)
        norm_b = np.linalg.norm(b_arr)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(dot / (norm_a * norm_b))
