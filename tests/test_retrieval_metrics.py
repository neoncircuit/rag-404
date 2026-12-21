"""
Tests for retrieval evaluation metrics.

Validates precision, recall, reciprocal rank, and MRR calculations
with boundary conditions and known inputs.
"""

import pytest

from src.eval.data_models import EvaluationSample
from src.eval.retrieval_metrics import (
    compute_retrieval_metrics,
    hit_rate_at_k,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)


class TestPrecisionAtK:
    """Tests for precision_at_k metric."""

    def test_perfect_precision(self) -> None:
        """All retrieved items are relevant."""
        retrieved = ["a", "b", "c"]
        relevant = {"a", "b", "c", "d"}
        assert precision_at_k(retrieved, relevant, k=3) == 1.0

    def test_partial_precision(self) -> None:
        """Some retrieved items are relevant."""
        retrieved = ["a", "x", "c"]
        relevant = {"a", "b", "c"}
        assert precision_at_k(retrieved, relevant, k=3) == pytest.approx(2 / 3)

    def test_zero_precision(self) -> None:
        """No retrieved items are relevant."""
        retrieved = ["x", "y", "z"]
        relevant = {"a", "b", "c"}
        assert precision_at_k(retrieved, relevant, k=3) == 0.0

    def test_empty_retrieved(self) -> None:
        """Empty retrieval list returns 0.0."""
        assert precision_at_k([], {"a", "b"}, k=5) == 0.0

    def test_k_limits_results(self) -> None:
        """Only top-K results are considered."""
        retrieved = ["a", "x", "c", "y"]
        relevant = {"a", "c"}
        assert precision_at_k(retrieved, relevant, k=2) == 0.5

    def test_k_larger_than_results(self) -> None:
        """K larger than retrieved list uses full list."""
        retrieved = ["a", "b"]
        relevant = {"a"}
        assert precision_at_k(retrieved, relevant, k=10) == 0.5


class TestRecallAtK:
    """Tests for recall_at_k metric."""

    def test_perfect_recall(self) -> None:
        """All relevant items are retrieved."""
        retrieved = ["a", "b", "c", "d"]
        relevant = {"a", "b"}
        assert recall_at_k(retrieved, relevant, k=4) == 1.0

    def test_partial_recall(self) -> None:
        """Some relevant items are retrieved."""
        retrieved = ["a", "x"]
        relevant = {"a", "b", "c"}
        assert recall_at_k(retrieved, relevant, k=2) == pytest.approx(1 / 3)

    def test_zero_recall(self) -> None:
        """No relevant items are retrieved."""
        retrieved = ["x", "y"]
        relevant = {"a", "b"}
        assert recall_at_k(retrieved, relevant, k=2) == 0.0

    def test_empty_relevant(self) -> None:
        """Empty relevant set returns 0.0."""
        assert recall_at_k(["a", "b"], set(), k=2) == 0.0

    def test_k_limits_results(self) -> None:
        """Only top-K results are considered."""
        retrieved = ["a", "x", "b"]
        relevant = {"a", "b"}
        assert recall_at_k(retrieved, relevant, k=2) == 0.5


class TestReciprocalRank:
    """Tests for reciprocal_rank metric."""

    def test_first_position(self) -> None:
        """First result is relevant."""
        assert reciprocal_rank(["a", "b", "c"], {"a"}) == 1.0

    def test_second_position(self) -> None:
        """Second result is relevant."""
        assert reciprocal_rank(["x", "a", "c"], {"a"}) == 0.5

    def test_third_position(self) -> None:
        """Third result is relevant."""
        assert reciprocal_rank(["x", "y", "a"], {"a"}) == pytest.approx(1 / 3)

    def test_no_relevant_found(self) -> None:
        """No relevant result in retrieval."""
        assert reciprocal_rank(["x", "y", "z"], {"a"}) == 0.0

    def test_empty_retrieved(self) -> None:
        """Empty retrieval list returns 0.0."""
        assert reciprocal_rank([], {"a"}) == 0.0


class TestMeanReciprocalRank:
    """Tests for mean_reciprocal_rank metric."""

    def test_perfect_mrr(self) -> None:
        """All queries have relevant result at position 1."""
        results = [["a", "b"], ["c", "d"]]
        relevant = [{"a"}, {"c"}]
        assert mean_reciprocal_rank(results, relevant) == 1.0

    def test_mixed_mrr(self) -> None:
        """Mixed reciprocal ranks."""
        results = [["a", "b"], ["x", "c"]]
        relevant = [{"a"}, {"c"}]
        assert mean_reciprocal_rank(results, relevant) == 0.75

    def test_zero_mrr(self) -> None:
        """No queries have relevant results."""
        results = [["x", "y"], ["z", "w"]]
        relevant = [{"a"}, {"b"}]
        assert mean_reciprocal_rank(results, relevant) == 0.0

    def test_empty_input(self) -> None:
        """Empty input returns 0.0."""
        assert mean_reciprocal_rank([], []) == 0.0


class TestComputeRetrievalMetrics:
    """Tests for the combined metrics helper."""

    def test_full_metrics(self) -> None:
        """Computes all retrieval metrics for a sample."""
        sample = EvaluationSample(
            query="test query",
            retrieved_chunk_ids=["a", "x", "b", "y", "c"],
            relevant_chunk_ids={"a", "b", "c"},
        )
        metrics = compute_retrieval_metrics(sample, k=5)

        assert metrics["precision_at_k"] == pytest.approx(3 / 5)
        assert metrics["recall_at_k"] == 1.0
        assert metrics["reciprocal_rank"] == 1.0
        assert metrics["ndcg_at_k"] == pytest.approx(0.8854598815714874)
        assert metrics["hit_rate_at_k"] == 1.0

    def test_empty_sample(self) -> None:
        """Sample with no retrieved or relevant IDs."""
        sample = EvaluationSample(query="test")
        metrics = compute_retrieval_metrics(sample, k=5)

        assert metrics["precision_at_k"] == 0.0
        assert metrics["recall_at_k"] == 0.0
        assert metrics["reciprocal_rank"] == 0.0
        assert metrics["ndcg_at_k"] == 0.0
        assert metrics["hit_rate_at_k"] == 0.0


class TestNDCGAtK:
    def test_perfect_order(self) -> None:
        assert ndcg_at_k(["a", "b", "c"], {"a", "b", "c"}, 3) == 1.0

    def test_relevant_docs_ranked_last(self) -> None:
        assert ndcg_at_k(["x", "y", "a", "b"], {"a", "b"}, 4) < 1.0

    def test_no_relevant_docs(self) -> None:
        assert ndcg_at_k(["x", "y"], {"a"}, 2) == 0.0

    def test_duplicate_keys_do_not_inflate_score(self) -> None:
        assert ndcg_at_k(["a", "a", "b", "b"], {"a", "b"}, 4) <= 1.0
        assert ndcg_at_k(["a", "a", "b", "b"], {"a", "b"}, 4) == pytest.approx(0.9197207891481876)

    def test_hand_computed_value(self) -> None:
        assert ndcg_at_k(["x", "a", "b"], {"a", "b"}, 3) == pytest.approx(0.6934264036172708)


class TestHitRateAtK:
    def test_hit(self) -> None:
        assert hit_rate_at_k(["x", "a"], {"a"}, 2) == 1.0

    def test_miss(self) -> None:
        assert hit_rate_at_k(["x", "y"], {"a"}, 2) == 0.0

    def test_relevant_outside_k(self) -> None:
        assert hit_rate_at_k(["x", "y", "a"], {"a"}, 2) == 0.0
