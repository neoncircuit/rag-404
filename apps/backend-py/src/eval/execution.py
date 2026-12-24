"""Per-run execution and JSON assembly for the evaluation runner."""

from __future__ import annotations

import json
from pathlib import Path

from src.eval.data_models import JUDGE_CRITERIA
from src.handlers import EvaluationError
from src.rag.evaluator import RAGEvaluator


def preflight_judge(judge) -> None:
    """
    Require one valid score for a real judging prompt before ingesting documents.

    Args:
        judge: Judge backend to try.

    Raises:
        EvaluationError: If the judge fails or replies without a score from 1 to 5.
    """
    evaluator = RAGEvaluator(config={"enabled": True}, judge=judge)
    try:
        result = evaluator.score_criterion(
            "faithfulness", "What colour is the sky?", "The sky is blue.", "The sky is blue."
        )
    except Exception as err:
        raise EvaluationError("judge preflight", str(err)) from err
    score = getattr(result, "score", None)
    if not isinstance(score, (int, float)) or not 1.0 <= float(score) <= 5.0:
        raw = getattr(result, "raw_response", "")
        raise EvaluationError("judge preflight", f"no valid score in reply: {raw!r}")


def judge_question(evaluator: RAGEvaluator, row: dict, answer: str, context: str) -> dict:
    """Score each criterion on its own, with the row's notes, and retain failures as null."""
    judge = {}
    for criterion in JUDGE_CRITERIA:
        try:
            result = evaluator.score_criterion(criterion, row["query"], context, answer, row["expected_answer_notes"])
            if result is None:
                judge[criterion] = {"score": None, "reasoning": None, "raw_response": None, "error": None}
            elif not isinstance(result.score, (int, float)) or not 1.0 <= float(result.score) <= 5.0:
                judge[criterion] = {
                    "score": None,
                    "reasoning": result.reasoning,
                    "raw_response": result.raw_response,
                    "error": "score outside 1-5",
                }
            else:
                judge[criterion] = {
                    "score": float(result.score),
                    "reasoning": result.reasoning,
                    "raw_response": result.raw_response,
                    "error": None,
                }
        except Exception as err:
            judge[criterion] = {"score": None, "reasoning": None, "raw_response": None, "error": str(err)}
    return judge


def write_json(path: Path, payload: dict) -> None:
    """Atomically write one evaluation JSON snapshot."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
