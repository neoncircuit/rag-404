"""
Retrieval evaluation metrics.

Pure mathematical functions for measuring retrieval quality.
No LLM or external dependencies required.
"""

import math

from src.eval.data_models import EvaluationSample


def precision_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate precision at K.

    Measures the fraction of top-K retrieved chunks that are actually relevant.

    Args:
        retrieved_ids: List of chunk IDs returned by the retriever, ranked by score.
        relevant_ids: Set of chunk IDs labeled as relevant by a domain expert.
        k: Number of top results to evaluate.

    Returns:
        Fraction of top-K results that are relevant (0.0 to 1.0).
    """
    top_k = retrieved_ids[:k]
    if not top_k:
        return 0.0
    return len(set(top_k) & relevant_ids) / len(top_k)


def recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate recall at K.

    Measures the fraction of all relevant chunks that were found in the top-K results.

    Args:
        retrieved_ids: List of chunk IDs returned by the retriever, ranked by score.
        relevant_ids: Set of chunk IDs labeled as relevant by a domain expert.
        k: Number of top results to evaluate.

    Returns:
        Fraction of all relevant chunks found in top-K results (0.0 to 1.0).
    """
    top_k = retrieved_ids[:k]
    if not relevant_ids:
        return 0.0
    return len(set(top_k) & relevant_ids) / len(relevant_ids)


def reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str]) -> float:
    """
    Calculate reciprocal rank for a single query.

    Returns 1/rank where rank is the position of the first relevant result.

    Args:
        retrieved_ids: List of chunk IDs returned by the retriever, ranked by score.
        relevant_ids: Set of chunk IDs labeled as relevant by a domain expert.

    Returns:
        Reciprocal rank (0.0 to 1.0). Returns 0.0 if no relevant result is found.
    """
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate normalized discounted cumulative gain at K.

    Binary relevance is used. Only the first occurrence of a relevant key earns
    gain; repeated keys keep their ranks but contribute zero gain.

    Args:
        retrieved_ids: Ranked list of retrieved chunk IDs.
        relevant_ids: Set of ground-truth relevant chunk IDs.
        k: Number of top results to evaluate.

    Returns:
        NDCG in the inclusive range 0.0 to 1.0.
    """
    if k <= 0 or not relevant_ids:
        return 0.0

    seen: set[str] = set()
    dcg = 0.0
    for rank, doc_id in enumerate(retrieved_ids[:k], start=1):
        if doc_id in relevant_ids and doc_id not in seen:
            dcg += 1.0 / math.log2(rank + 1)
            seen.add(doc_id)

    ideal_hits = min(len(relevant_ids), k)
    if ideal_hits == 0:
        return 0.0
    ideal_dcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    if ideal_dcg == 0:
        return 0.0
    return min(1.0, dcg / ideal_dcg)


def hit_rate_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
    """
    Calculate whether at least one relevant result appears in the top K.

    Args:
        retrieved_ids: Ranked list of retrieved chunk IDs.
        relevant_ids: Set of ground-truth relevant chunk IDs.
        k: Number of top results to evaluate.

    Returns:
        1.0 if a relevant ID is in the top K, otherwise 0.0.
    """
    if k <= 0:
        return 0.0
    return 1.0 if relevant_ids & set(retrieved_ids[:k]) else 0.0


def mean_reciprocal_rank(
    queries_results: list[list[str]],
    queries_relevant: list[set[str]],
) -> float:
    """
    Calculate Mean Reciprocal Rank across multiple queries.

    Averages the reciprocal rank across all queries. Higher is better.

    Args:
        queries_results: List of retrieved ID lists, one per query.
        queries_relevant: List of relevant ID sets, one per query.

    Returns:
        Average reciprocal rank across all queries (0.0 to 1.0).
    """
    if not queries_results:
        return 0.0
    total = 0.0
    for retrieved, relevant in zip(queries_results, queries_relevant, strict=True):
        total += reciprocal_rank(retrieved, relevant)
    return total / len(queries_results)


def compute_retrieval_metrics(
    sample: EvaluationSample,
    k: int = 5,
) -> dict[str, float]:
    """
    Compute all retrieval metrics for a single evaluation sample.

    Args:
        sample: Evaluation sample with retrieved and relevant chunk IDs.
        k: Number of top results to evaluate.

    Returns:
        Dict with precision_at_k, recall_at_k, and reciprocal_rank scores.
    """
    return {
        "precision_at_k": precision_at_k(sample.retrieved_chunk_ids, sample.relevant_chunk_ids, k),
        "recall_at_k": recall_at_k(sample.retrieved_chunk_ids, sample.relevant_chunk_ids, k),
        "reciprocal_rank": reciprocal_rank(sample.retrieved_chunk_ids, sample.relevant_chunk_ids),
        "ndcg_at_k": ndcg_at_k(sample.retrieved_chunk_ids, sample.relevant_chunk_ids, k),
        "hit_rate_at_k": hit_rate_at_k(sample.retrieved_chunk_ids, sample.relevant_chunk_ids, k),
    }
