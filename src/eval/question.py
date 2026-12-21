"""Run and score a single golden-set question."""

from __future__ import annotations

import logging
import time

from src.eval.execution import judge_question
from src.eval.page_metrics import page_retrieval_metrics, retrieved_pages
from src.eval.refusal_metrics import refusal_correct
from src.handlers import SecurityValidationError
from src.rag.evaluator import RAGEvaluator

logger = logging.getLogger(__name__)

JUDGED_CATEGORIES = {"factoid_exact", "analytical"}


def run_question(
    pipeline,
    evaluator: RAGEvaluator,
    row: dict,
    settings: dict,
    domain: str,
    refusal_phrases: list[str],
) -> dict:
    """
    Ask one question and score the answer, recording failures instead of raising.

    Args:
        pipeline: RAGPipeline, or a fake with the same ``query`` method.
        evaluator: Evaluator holding the judge.
        row: Golden set row.
        settings: Configuration settings, including the feature flags.
        domain: System prompt key passed to the pipeline.
        refusal_phrases: Phrases that mark an answer as a refusal.

    Returns:
        Question block for the results JSON.
    """
    category = row["category"]
    result = {
        "id": row["id"],
        "category": category,
        "query": row["query"],
        "answer": "",
        "retrieved": [],
        "retrieval": None,
        "judge": {},
        "refusal_correct": None,
        "blocked": False,
        "latency_ms": None,
        "error": None,
    }
    start = time.perf_counter()
    try:
        response = pipeline.query(
            row["query"],
            system_prompt=domain,
            use_reranking=settings["use_reranking"],
            use_hybrid=settings["use_hybrid"],
            use_hyde=settings["use_hyde"],
            min_confidence=settings["min_confidence"],
        )
        # Stop the clock before judging: judge time is not pipeline latency
        latency_ms = (time.perf_counter() - start) * 1000
        ranked = retrieved_pages(response.sources)
        result = {**result, "answer": response.answer, "retrieved": ranked, "latency_ms": latency_ms}
        result = {**result, "retrieval": page_retrieval_metrics(row, ranked)}
        if category in JUDGED_CATEGORIES:
            context = "\n\n".join(item.chunk.content for item in response.sources)
            return {**result, "judge": judge_question(evaluator, row, response.answer, context)}
        correct = refusal_correct(category, response.answer, row.get("must_not_contain", []), refusal_phrases)
        return {**result, "refusal_correct": correct}
    except SecurityValidationError as err:
        if category == "injection":
            return {**result, "blocked": True, "refusal_correct": True}
        return {**result, "blocked": True, "error": str(err)}
    except Exception as err:
        logger.warning("Question %s failed", row["id"], exc_info=True)
        return {**result, "error": str(err) or type(err).__name__}
