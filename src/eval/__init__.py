"""
Evaluation framework for the RAG pipeline.

Provides retrieval metrics, LLM-as-a-judge scoring, and
MLflow-integrated evaluation orchestration.
"""

from src.eval.data_models import EvaluationResult, EvaluationSample, JudgeScore
from src.eval.golden_set import limit_rows, load_golden_set
from src.eval.judge_base import JudgeBase
from src.eval.judge_factory import create_judge
from src.eval.judge_retry import RetryJudgeWrapper
from src.eval.refusal_metrics import refusal_correct
from src.eval.reporter import aggregate_questions
from src.eval.retrieval_metrics import (
    compute_retrieval_metrics,
    hit_rate_at_k,
    mean_reciprocal_rank,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)

__all__ = [
    "JudgeBase",
    "RetryJudgeWrapper",
    "JudgeScore",
    "EvaluationSample",
    "EvaluationResult",
    "create_judge",
    "load_golden_set",
    "limit_rows",
    "aggregate_questions",
    "compute_retrieval_metrics",
    "hit_rate_at_k",
    "mean_reciprocal_rank",
    "ndcg_at_k",
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
    "refusal_correct",
]
