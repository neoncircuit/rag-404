"""
RAG evaluation orchestrator.

Combines retrieval metrics with LLM-as-a-judge scoring and
logs all results to MLflow for experiment tracking.
"""

import logging
import time
from statistics import mean

from config import get_model_config, get_prompt_config
from src.eval.data_models import EvaluationResult, EvaluationSample, JudgeScore
from src.eval.judge_base import JudgeBase
from src.eval.judge_factory import create_judge
from src.eval.retrieval_metrics import compute_retrieval_metrics
from src.utils.mlflow_client import MLflowClient

logger = logging.getLogger(__name__)


class RAGEvaluator:
    """
    Orchestrates RAG evaluation: retrieval metrics and LLM-as-a-judge scoring.

    Integrates retrieval metrics (Precision@K, Recall@K, MRR) with
    LLM-judge scoring (faithfulness, relevance, completeness) and
    logs all metrics to MLflow.

    Args:
        config: Evaluation config dict. Loaded from model_config if None.
        mlflow_client: Optional MLflow client. Created from config if None.
    """

    def __init__(
        self,
        config: dict | None = None,
        mlflow_client: MLflowClient | None = None,
        judge: JudgeBase | None = None,
    ) -> None:
        model_cfg = get_model_config()
        self._config = config or model_cfg.get("advanced_rag", {}).get("evaluation", {})
        self._enabled = self._config.get("enabled", False)
        self._criteria = self._config.get("scoring_criteria", {})
        self._k = self._config.get("k", 5)
        self._prompt_config = get_prompt_config()
        self._judge: JudgeBase | None = judge

        _mlflow_cfg = model_cfg.get("mlflow", {})
        if mlflow_client is not None:
            self._mlflow = mlflow_client
        else:
            self._mlflow = MLflowClient.from_config(_mlflow_cfg)

        if self._enabled and self._judge is None:
            self._judge = create_judge()

    @property
    def enabled(self) -> bool:
        """
        Whether evaluation is enabled.

        Returns:
            True if evaluation is enabled in config.
        """
        return self._enabled

    @property
    def judge(self) -> JudgeBase | None:
        """
        The configured judge backend.

        Returns:
            JudgeBase instance if evaluation is enabled, None otherwise.
        """
        return self._judge

    def evaluate_retrieval(
        self,
        retrieved_ids: list[str],
        relevant_ids: set[str],
        k: int = 0,
    ) -> dict[str, float]:
        """
        Compute retrieval metrics for a single query.

        Args:
            retrieved_ids: Ranked list of retrieved chunk IDs.
            relevant_ids: Set of ground-truth relevant chunk IDs.
            k: Evaluation depth. Uses config default if 0.

        Returns:
            Dict with precision_at_k, recall_at_k, and reciprocal_rank scores.
        """
        if k <= 0:
            k = self._k
        sample = EvaluationSample(
            query="",
            retrieved_chunk_ids=retrieved_ids,
            relevant_chunk_ids=relevant_ids,
        )
        return compute_retrieval_metrics(sample, k=k)

    def _format_prompt(self, template_name: str, **kwargs: str) -> str:
        """
        Format a judge prompt template with the given values.

        Args:
            template_name: Key in prompt_templates.yaml (e.g., "judge_faithfulness").
            **kwargs: Template variables (context, answer, query).

        Returns:
            Formatted prompt string.
        """
        template = self._prompt_config.get(template_name, "")
        return template.format(**kwargs)

    def score_criterion(self, criterion: str, query: str, context: str, answer: str) -> JudgeScore | None:
        """
        Score a single criterion using the judge.

        Args:
            criterion: Criterion name (faithfulness, relevance, completeness).
            query: The user question.
            context: Retrieved context text.
            answer: Generated answer text.

        Returns:
            JudgeScore if criterion is enabled and judge is available, None otherwise.
        """
        if not self._criteria.get(criterion, True):
            return None
        if self._judge is None:
            return None

        template_name = f"judge_{criterion}"
        kwargs: dict[str, str] = {"answer": answer}

        if criterion == "faithfulness":
            kwargs["context"] = context
        elif criterion == "relevance":
            kwargs["query"] = query
        elif criterion == "completeness":
            kwargs["query"] = query
            kwargs["context"] = context

        prompt = self._format_prompt(template_name, **kwargs)
        return self._judge.score(prompt)

    def evaluate_generation(
        self,
        query: str,
        context: str,
        answer: str,
    ) -> dict[str, JudgeScore]:
        """
        Score a generated answer on all configured criteria.

        Args:
            query: The user question.
            context: Retrieved context text.
            answer: Generated answer text.

        Returns:
            Dict mapping criterion name to JudgeScore.
        """
        scores: dict[str, JudgeScore] = {}
        for criterion in ("faithfulness", "relevance", "completeness"):
            try:
                score = self.score_criterion(criterion, query, context, answer)
            except Exception:
                logger.warning("Judge criterion %s failed", criterion, exc_info=True)
                continue
            if score is not None:
                scores[criterion] = score
        return scores

    def evaluate(self, sample: EvaluationSample, k: int = 0) -> EvaluationResult:
        """
        Run full evaluation on a single sample.

        Combines retrieval metrics with generation scoring.

        Args:
            sample: Evaluation sample with query, context, answer, and relevance labels.
            k: Retrieval evaluation depth. Uses config default if 0.

        Returns:
            Complete EvaluationResult.
        """
        start = time.perf_counter()

        if k <= 0:
            k = self._k

        retrieval = compute_retrieval_metrics(sample, k=k)

        generation = self.evaluate_generation(
            query=sample.query,
            context=sample.context,
            answer=sample.generated_answer,
        )

        elapsed_ms = (time.perf_counter() - start) * 1000

        return EvaluationResult(
            sample=sample,
            precision_at_k=retrieval["precision_at_k"],
            recall_at_k=retrieval["recall_at_k"],
            mrr=retrieval["reciprocal_rank"],
            ndcg_at_k=retrieval["ndcg_at_k"],
            hit_rate_at_k=retrieval["hit_rate_at_k"],
            faithfulness=generation.get("faithfulness"),
            relevance=generation.get("relevance"),
            completeness=generation.get("completeness"),
            latency_ms=elapsed_ms,
        )

    def run_evaluation(
        self,
        samples: list[EvaluationSample],
        k: int = 0,
    ) -> list[EvaluationResult]:
        """
        Run evaluation across multiple samples with MLflow logging.

        Opens a single MLflow run named "evaluation", logs the judge
        backend and model as params, computes per-sample metrics, and
        logs aggregate metrics at the end.

        Args:
            samples: List of evaluation samples.
            k: Retrieval evaluation depth. Uses config default if 0.

        Returns:
            List of EvaluationResult, one per sample.
        """
        results: list[EvaluationResult] = []

        with self._mlflow.start_run(run_name="evaluation"):
            if self._judge is not None:
                self._mlflow.log_params(
                    {
                        "judge_backend": self._judge.backend_name,
                        "judge_model": self._judge.model_name,
                    }
                )
            self._mlflow.log_params(
                {
                    "num_samples": len(samples),
                    "eval_k": k or self._k,
                }
            )

            for i, sample in enumerate(samples):
                result = self.evaluate(sample, k=k)
                results.append(result)

                per_sample = {
                    f"sample_{i}_precision_at_k": result.precision_at_k,
                    f"sample_{i}_recall_at_k": result.recall_at_k,
                    f"sample_{i}_mrr": result.mrr,
                    f"sample_{i}_ndcg_at_k": result.ndcg_at_k,
                    f"sample_{i}_hit_rate_at_k": result.hit_rate_at_k,
                    f"sample_{i}_latency_ms": result.latency_ms,
                }
                if result.faithfulness is not None:
                    per_sample[f"sample_{i}_faithfulness"] = result.faithfulness.score
                if result.relevance is not None:
                    per_sample[f"sample_{i}_relevance"] = result.relevance.score
                if result.completeness is not None:
                    per_sample[f"sample_{i}_completeness"] = result.completeness.score

                self._mlflow.log_metrics(per_sample)

            aggregate = self._compute_aggregates(results)
            if aggregate:
                self._mlflow.log_metrics(aggregate)

        return results

    def _compute_aggregates(self, results: list[EvaluationResult]) -> dict[str, float]:
        """
        Compute aggregate metrics across all evaluation results.

        Args:
            results: List of evaluation results.

        Returns:
            Dict of aggregate metric name to mean value.
        """
        aggregates: dict[str, float] = {}

        if not results:
            return aggregates

        aggregates["mean_precision_at_k"] = mean(r.precision_at_k for r in results)
        aggregates["mean_recall_at_k"] = mean(r.recall_at_k for r in results)
        aggregates["mean_mrr"] = mean(r.mrr for r in results)
        aggregates["mean_ndcg_at_k"] = mean(r.ndcg_at_k for r in results)
        aggregates["mean_hit_rate_at_k"] = mean(r.hit_rate_at_k for r in results)
        aggregates["mean_latency_ms"] = mean(r.latency_ms for r in results)

        faithfulness_scores = [r.faithfulness.score for r in results if r.faithfulness is not None]
        if faithfulness_scores:
            aggregates["mean_faithfulness"] = mean(faithfulness_scores)

        relevance_scores = [r.relevance.score for r in results if r.relevance is not None]
        if relevance_scores:
            aggregates["mean_relevance"] = mean(relevance_scores)

        completeness_scores = [r.completeness.score for r in results if r.completeness is not None]
        if completeness_scores:
            aggregates["mean_completeness"] = mean(completeness_scores)

        return aggregates
