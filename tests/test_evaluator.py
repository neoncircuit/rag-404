"""
Tests for the RAG evaluation orchestrator.

Uses mocked judge backends and MLflow client. No external services required.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.eval.data_models import EvaluationResult, EvaluationSample, JudgeScore
from src.rag.evaluator import RAGEvaluator
from src.utils.mlflow_client import MLflowClient


@pytest.fixture
def mock_mlflow() -> MagicMock:
    """Create a mock MLflow client."""
    mlflow = MagicMock(spec=MLflowClient)
    mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
    mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)
    return mlflow


@pytest.fixture
def mock_judge() -> MagicMock:
    """Create a mock judge that returns a fixed score."""
    judge = MagicMock()
    judge.backend_name = "mock"
    judge.model_name = "mock-model"
    judge.score.return_value = JudgeScore(score=4.0, reasoning="Good answer", raw_response="4 - Good answer")
    return judge


@pytest.fixture
def disabled_evaluator(mock_mlflow: MagicMock) -> RAGEvaluator:
    """Create an evaluator with evaluation disabled."""
    return RAGEvaluator(
        config={"enabled": False},
        mlflow_client=mock_mlflow,
    )


@pytest.fixture
def enabled_evaluator(mock_mlflow: MagicMock, mock_judge: MagicMock) -> RAGEvaluator:
    """Create an evaluator with evaluation enabled and mock judge."""
    with patch("src.rag.evaluator.create_judge", return_value=mock_judge):
        evaluator = RAGEvaluator(
            config={
                "enabled": True,
                "scoring_criteria": {
                    "faithfulness": True,
                    "relevance": True,
                    "completeness": True,
                },
                "k": 5,
            },
            mlflow_client=mock_mlflow,
        )
    evaluator._judge = mock_judge
    return evaluator


class TestRAGEvaluatorDisabled:
    """Tests for the evaluator when disabled."""

    def test_enabled_property(self, disabled_evaluator: RAGEvaluator) -> None:
        """Evaluator reports disabled state."""
        assert disabled_evaluator.enabled is False

    def test_no_judge_when_disabled(self, disabled_evaluator: RAGEvaluator) -> None:
        """Judge is None when evaluation is disabled."""
        assert disabled_evaluator.judge is None

    def test_evaluate_retrieval_works(self, disabled_evaluator: RAGEvaluator) -> None:
        """Retrieval metrics work even when evaluation is disabled."""
        result = disabled_evaluator.evaluate_retrieval(
            retrieved_ids=["a", "b", "c"],
            relevant_ids={"a", "b"},
            k=3,
        )
        assert result["precision_at_k"] == pytest.approx(2 / 3)
        assert result["recall_at_k"] == 1.0


class TestRAGEvaluatorEnabled:
    """Tests for the evaluator when enabled."""

    def test_enabled_property(self, enabled_evaluator: RAGEvaluator) -> None:
        """Evaluator reports enabled state."""
        assert enabled_evaluator.enabled is True

    def test_judge_available(self, enabled_evaluator: RAGEvaluator) -> None:
        """Judge backend is available when enabled."""
        assert enabled_evaluator.judge is not None

    def test_evaluate_retrieval(self, enabled_evaluator: RAGEvaluator) -> None:
        """Retrieval metrics compute correctly."""
        result = enabled_evaluator.evaluate_retrieval(
            retrieved_ids=["a", "b", "x"],
            relevant_ids={"a", "b", "c"},
            k=3,
        )
        assert result["precision_at_k"] == pytest.approx(2 / 3)
        assert result["recall_at_k"] == pytest.approx(2 / 3)
        assert result["reciprocal_rank"] == 1.0
        assert result["ndcg_at_k"] == pytest.approx(0.7653606369886217)
        assert result["hit_rate_at_k"] == 1.0

    def test_evaluate_generation(self, enabled_evaluator: RAGEvaluator) -> None:
        """Generation scoring returns all criteria."""
        scores = enabled_evaluator.evaluate_generation(
            query="What is RAG?",
            context="RAG is retrieval-augmented generation.",
            answer="RAG combines retrieval with generation.",
        )
        assert "faithfulness" in scores
        assert "relevance" in scores
        assert "completeness" in scores
        assert scores["faithfulness"].score == 4.0

    def test_evaluate_full(self, enabled_evaluator: RAGEvaluator) -> None:
        """Full evaluation produces a complete EvaluationResult."""
        sample = EvaluationSample(
            query="What is RAG?",
            relevant_chunk_ids={"a", "b"},
            retrieved_chunk_ids=["a", "x", "b"],
            context="RAG is retrieval-augmented generation.",
            generated_answer="RAG combines retrieval with generation.",
        )
        result = enabled_evaluator.evaluate(sample, k=3)

        assert isinstance(result, EvaluationResult)
        assert result.precision_at_k == pytest.approx(2 / 3)
        assert result.recall_at_k == 1.0
        assert result.mrr == 1.0
        assert result.ndcg_at_k == pytest.approx(0.9197207891481876)
        assert result.hit_rate_at_k == 1.0
        assert result.faithfulness is not None
        assert result.faithfulness.score == 4.0
        assert result.relevance is not None
        assert result.completeness is not None
        assert result.latency_ms > 0

    def test_evaluate_empty_sample(self, enabled_evaluator: RAGEvaluator) -> None:
        """Evaluation handles empty sample gracefully."""
        sample = EvaluationSample(query="test")
        result = enabled_evaluator.evaluate(sample)

        assert result.precision_at_k == 0.0
        assert result.recall_at_k == 0.0
        assert result.mrr == 0.0


class TestRunEvaluation:
    """Tests for the batch evaluation with MLflow logging."""

    def test_run_evaluation_logs_to_mlflow(self, enabled_evaluator: RAGEvaluator, mock_mlflow: MagicMock) -> None:
        """run_evaluation logs params and metrics to MLflow."""
        samples = [
            EvaluationSample(
                query="Q1",
                relevant_chunk_ids={"a"},
                retrieved_chunk_ids=["a"],
                context="Context 1",
                generated_answer="Answer 1",
            ),
            EvaluationSample(
                query="Q2",
                relevant_chunk_ids={"b"},
                retrieved_chunk_ids=["x"],
                context="Context 2",
                generated_answer="Answer 2",
            ),
        ]

        results = enabled_evaluator.run_evaluation(samples, k=3)

        assert len(results) == 2
        mock_mlflow.start_run.assert_called_once()
        mock_mlflow.log_params.assert_called()

    def test_run_evaluation_returns_results(self, enabled_evaluator: RAGEvaluator) -> None:
        """run_evaluation returns one result per sample."""
        samples = [EvaluationSample(query=f"Q{i}") for i in range(3)]
        results = enabled_evaluator.run_evaluation(samples)

        assert len(results) == 3
        for r in results:
            assert isinstance(r, EvaluationResult)


class TestComputeAggregates:
    """Tests for aggregate metric computation."""

    def test_aggregate_metrics(self, enabled_evaluator: RAGEvaluator) -> None:
        """Aggregates compute mean values correctly."""
        results = [
            EvaluationResult(
                sample=EvaluationSample(query="Q1"),
                precision_at_k=0.8,
                recall_at_k=1.0,
                mrr=1.0,
                ndcg_at_k=0.9,
                hit_rate_at_k=1.0,
                latency_ms=100.0,
            ),
            EvaluationResult(
                sample=EvaluationSample(query="Q2"),
                precision_at_k=0.4,
                recall_at_k=0.5,
                mrr=0.5,
                ndcg_at_k=0.7,
                hit_rate_at_k=0.5,
                latency_ms=200.0,
            ),
        ]

        aggregates = enabled_evaluator._compute_aggregates(results)

        assert aggregates["mean_precision_at_k"] == pytest.approx(0.6)
        assert aggregates["mean_recall_at_k"] == pytest.approx(0.75)
        assert aggregates["mean_mrr"] == pytest.approx(0.75)
        assert aggregates["mean_ndcg_at_k"] == pytest.approx(0.8)
        assert aggregates["mean_hit_rate_at_k"] == pytest.approx(0.75)
        assert aggregates["mean_latency_ms"] == pytest.approx(150.0)

    def test_aggregate_with_judge_scores(self, enabled_evaluator: RAGEvaluator) -> None:
        """Aggregates include judge scores when present."""
        results = [
            EvaluationResult(
                sample=EvaluationSample(query="Q1"),
                faithfulness=JudgeScore(4.0, "Good", "4 - Good"),
                relevance=JudgeScore(5.0, "Perfect", "5 - Perfect"),
                completeness=JudgeScore(3.0, "Partial", "3 - Partial"),
            ),
            EvaluationResult(
                sample=EvaluationSample(query="Q2"),
                faithfulness=JudgeScore(2.0, "Weak", "2 - Weak"),
                relevance=JudgeScore(3.0, "OK", "3 - OK"),
                completeness=JudgeScore(4.0, "Good", "4 - Good"),
            ),
        ]

        aggregates = enabled_evaluator._compute_aggregates(results)

        assert aggregates["mean_faithfulness"] == pytest.approx(3.0)
        assert aggregates["mean_relevance"] == pytest.approx(4.0)
        assert aggregates["mean_completeness"] == pytest.approx(3.5)

    def test_aggregate_empty(self, enabled_evaluator: RAGEvaluator) -> None:
        """Empty results return empty aggregates."""
        aggregates = enabled_evaluator._compute_aggregates([])
        assert aggregates == {}
