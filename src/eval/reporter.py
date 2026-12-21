"""Aggregation helpers for unified evaluation reports."""

from collections import defaultdict
from collections.abc import Iterable

METRIC_NAMES = (
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
    "ndcg_at_k",
    "hit_rate_at_k",
)
JUDGE_NAMES = ("faithfulness", "relevance", "completeness")


def _average(values: Iterable[float]) -> float:
    """Return the arithmetic mean of a non-empty value iterable."""
    items = list(values)
    return sum(items) / len(items) if items else 0.0


def aggregate_questions(questions: list[dict]) -> dict:
    """Aggregate valid metrics and judge scores, retaining sample counts."""
    return {"overall": _aggregate(questions), "by_category": _by_category(questions)}


def _by_category(questions: list[dict]) -> dict:
    """Aggregate questions grouped by category."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for question in questions:
        grouped[question.get("category", "unknown")].append(question)
    return {category: _aggregate(items) for category, items in grouped.items()}


def _aggregate(questions: list[dict]) -> dict:
    """Build one flat aggregate block with ``n_<metric>`` and ``mean_<metric>`` fields."""
    result: dict = {"n": len(questions)}

    for metric in METRIC_NAMES:
        values = [
            question["retrieval"][metric]
            for question in questions
            if question.get("retrieval") is not None
            and isinstance(question["retrieval"].get(metric), (int, float))
            and 1.0 >= float(question["retrieval"][metric]) >= 0.0
        ]
        result[f"n_{metric}"] = len(values)
        if values:
            result[f"mean_{metric}"] = _average(values)

    for judge_name in JUDGE_NAMES:
        values = []
        for question in questions:
            judge = question.get("judge") or {}
            entry = judge.get(judge_name) if isinstance(judge, dict) else None
            if not isinstance(entry, dict):
                continue
            score = entry.get("score")
            if isinstance(score, (int, float)) and 1.0 <= float(score) <= 5.0:
                values.append(float(score))
        result[f"n_{judge_name}"] = len(values)
        if values:
            result[f"mean_{judge_name}"] = _average(values)

    latencies = [question["latency_ms"] for question in questions if question.get("latency_ms") is not None]
    if latencies:
        result["mean_latency_ms"] = _average(latencies)

    refusals = [
        question["refusal_correct"] for question in questions if isinstance(question.get("refusal_correct"), bool)
    ]
    if refusals:
        result["n_refusal_correct"] = len(refusals)
        result["mean_refusal_correct"] = _average([float(value) for value in refusals])

    return result
