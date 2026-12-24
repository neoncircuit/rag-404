"""
Data models for the evaluation pipeline.

Defines structured types for judge scores, evaluation samples,
and evaluation results used throughout the evaluation framework.
"""

from dataclasses import dataclass, field

JUDGE_CRITERIA = ("faithfulness", "relevance", "completeness", "correctness")


@dataclass
class JudgeScore:
    """
    A single scored dimension from an LLM judge.

    Attributes:
        score: Numeric score on 1-5 scale.
        reasoning: One-sentence justification from the judge.
        raw_response: Unparsed LLM output for debugging.
    """

    score: float
    reasoning: str
    raw_response: str


@dataclass
class EvaluationSample:
    """
    A single test case for evaluation.

    Attributes:
        query: The user question.
        expected_answer: Reference answer or notes from a domain expert (optional).
        relevant_chunk_ids: Chunk IDs labeled relevant by a domain expert.
        retrieved_chunk_ids: Chunk IDs returned by the retriever, ranked by score.
        context: The context text that was provided to the generator.
        generated_answer: The answer produced by the RAG pipeline.
    """

    query: str
    expected_answer: str = ""
    relevant_chunk_ids: set[str] = field(default_factory=set)
    retrieved_chunk_ids: list[str] = field(default_factory=list)
    context: str = ""
    generated_answer: str = ""


@dataclass
class EvaluationResult:
    """
    Complete evaluation result for a single sample.

    Attributes:
        sample: The original evaluation sample.
        precision_at_k: Precision at K score (0.0-1.0).
        recall_at_k: Recall at K score (0.0-1.0).
        mrr: Reciprocal rank for this query (0.0-1.0).
        ndcg_at_k: Normalized discounted cumulative gain at K (0.0-1.0).
        hit_rate_at_k: Whether any relevant result appears in the top K (0.0-1.0).
        faithfulness: Judge score for answer-to-context faithfulness.
        relevance: Judge score for answer-to-query relevance.
        completeness: Judge score for coverage of key points.
        correctness: Judge score for agreement with the expected answer, None without one.
        latency_ms: Time taken for evaluation in milliseconds.
    """

    sample: EvaluationSample
    precision_at_k: float = 0.0
    recall_at_k: float = 0.0
    mrr: float = 0.0
    ndcg_at_k: float = 0.0
    hit_rate_at_k: float = 0.0
    faithfulness: JudgeScore | None = None
    relevance: JudgeScore | None = None
    completeness: JudgeScore | None = None
    correctness: JudgeScore | None = None
    latency_ms: float = 0.0
