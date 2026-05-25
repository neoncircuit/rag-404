"""
Evaluation framework for the RAG pipeline.

Provides retrieval metrics, LLM-as-a-judge scoring, and
MLflow-integrated evaluation orchestration.
"""

from src.eval.data_models import EvaluationResult, EvaluationSample, JudgeScore
from src.eval.judge_base import JudgeBase
from src.eval.judge_factory import create_judge
from src.eval.retrieval_metrics import (
    compute_retrieval_metrics,
    mean_reciprocal_rank,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)

__all__ = [
    "JudgeBase",
    "JudgeScore",
    "EvaluationSample",
    "EvaluationResult",
    "create_judge",
    "compute_retrieval_metrics",
    "mean_reciprocal_rank",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
]
