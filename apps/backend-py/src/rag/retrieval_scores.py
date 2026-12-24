"""
Logs the scores of the retrieved chunks to MLflow.
"""

from src.rag.retriever import RetrievalResult
from src.utils.mlflow_client import MLflowClient


def log_retrieval_scores(mlflow: MLflowClient, results: list[RetrievalResult]) -> None:
    """
    Log the average, lowest and highest score. Does nothing without scores.

    Args:
        mlflow: Client with an open run.
        results: Retrieved chunks after filtering.
    """
    scores = [r.score for r in results if hasattr(r, "score") and r.score is not None]
    if scores:
        mlflow.log_metrics(
            {
                "avg_retrieval_score": sum(scores) / len(scores),
                "min_retrieval_score": min(scores),
                "max_retrieval_score": max(scores),
            }
        )
