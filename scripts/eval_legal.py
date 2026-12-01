"""
Legal domain RAG evaluation script.

Runs evaluation of the RAG pipeline on a sample court document, comparing model
and feature configurations. Uses an LLM-as-a-judge for scoring on faithfulness,
relevance, and completeness (1-5 scale).

The default judge is the local Ollama backend so the run stays fully offline
and privacy-first. Cloud judges (Gemini, Anthropic) are available via CLI flags
for users who explicitly opt in.

Usage:
    python scripts/eval_legal.py
    python scripts/eval_legal.py --judge-backend gemini --judge-model gemini-2.5-flash
    python scripts/eval_legal.py --configs basic,legacy
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

from config import get_model_config
from src.eval.data_models import JudgeScore
from src.eval.judge_factory import create_judge
from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import create_client
from src.rag.evaluator import RAGEvaluator
from src.rag.pipeline import RAGPipeline

load_dotenv()

COURT_PDF = Path("data/samples/1487-1994-sjls-jul-171.pdf")


@dataclass
class LegalQuery:
    """
    A legal domain evaluation query.

    Attributes:
        query: The question to ask the RAG pipeline.
        category: Query category for result grouping.
        expected_keywords: Keywords expected in a good answer.
        description: Human-readable description of what this tests.
    """

    query: str
    category: str
    expected_keywords: list[str] = field(default_factory=list)
    description: str = ""


LEGAL_QUERIES: list[LegalQuery] = [
    LegalQuery(
        query="Who was the plaintiff in Pang Koi Fa v Lim Djoe Phing and what was her relationship to the deceased?",
        category="entity",
        expected_keywords=["Pang Koi Fa", "mother", "Lim Djoe Phing", "daughter"],
        description="Tests separation of people and their legal roles",
    ),
    LegalQuery(
        query="What negligent act did the defendant commit during the operation on 6 June 1985?",
        category="fact",
        expected_keywords=["negligence", "operation", "6 June 1985", "Lim Djoe Phing"],
        description="Tests factual retrieval of a specific event",
    ),
    LegalQuery(
        query="What was the outcome for the plaintiff's daughter after the operation?",
        category="fact",
        expected_keywords=["died", "death", "daughter", "operation"],
        description="Tests outcome retrieval without conflating parties",
    ),
    LegalQuery(
        query="Which two House of Lords decisions did Amarjeet JC treat as laying down Singapore law on nervous shock?",
        category="doctrine",
        expected_keywords=["McLoughlin", "O'Brian", "House of Lords", "Singapore law"],
        description="Tests retrieval of cited precedents",
    ),
    LegalQuery(
        query="According to the article, what are the three proximities Lord Wilberforce laid down in McLoughlin?",
        category="doctrine",
        expected_keywords=["proximity", "Lord Wilberforce", "McLoughlin", "three"],
        description="Tests accurate recounting of legal doctrine",
    ),
    LegalQuery(
        query="What three-stage test for duty of care did Amarjeet JC derive from Caparo v Dickman?",
        category="doctrine",
        expected_keywords=["Caparo", "Dickman", "three-stage", "duty of care"],
        description="Tests doctrinal test extraction",
    ),
    LegalQuery(
        query="Why did the court find the second and third proximities satisfied in this case?",
        category="reasoning",
        expected_keywords=["proximity", "satisfied", "relationship", "shock"],
        description="Tests understanding of judicial reasoning",
    ),
    LegalQuery(
        query="What concerns or criticisms does the article raise about extending nervous shock to medical negligence?",
        category="critique",
        expected_keywords=["concern", "criticism", "medical negligence", "nervous shock"],
        description="Tests retrieval of analytic commentary",
    ),
]


@dataclass
class EvalConfig:
    """
    Configuration for a single evaluation run.

    Attributes:
        label: Human-readable label for display.
        model_name: Ollama model to use.
        chunk_strategy: Chunking strategy name.
        system_prompt: Domain key or custom prompt passed to RAGPipeline.query().
        use_reranking: Enable cross-encoder reranking.
        use_hybrid: Enable hybrid search (BM25 + dense).
        use_hyde: Enable HyDE query expansion.
    """

    label: str
    model_name: str
    chunk_strategy: str = "sentences"
    system_prompt: str = "legal"
    use_reranking: bool = False
    use_hybrid: bool = False
    use_hyde: bool = False


CONFIGURATIONS: list[EvalConfig] = [
    EvalConfig(
        label="Basic Legal",
        model_name="qwen2.5:7b",
        system_prompt="legal",
    ),
    EvalConfig(
        label="Full Legal",
        model_name="qwen2.5:7b",
        chunk_strategy="recursive",
        system_prompt="legal",
        use_reranking=True,
        use_hybrid=True,
        use_hyde=True,
    ),
    EvalConfig(
        label="Legacy Prompt",
        model_name="qwen2.5:7b",
        system_prompt=("You are a helpful legal assistant. Answer the question based on the context provided."),
    ),
]


def _build_context(sources: list) -> str:
    """
    Reconstruct context text from retrieval results for judge scoring.

    Args:
        sources: List of RetrievalResult from pipeline query.

    Returns:
        Concatenated context text from all source chunks.
    """
    parts: list[str] = []
    for s in sources:
        if hasattr(s, "chunk") and hasattr(s.chunk, "content"):
            parts.append(s.chunk.content)
    return "\n\n".join(parts)


def _run_configuration(
    pipeline: RAGPipeline,
    evaluator: RAGEvaluator,
    config: EvalConfig,
    queries: list[LegalQuery],
    delay_s: float = 0.0,
    min_confidence: float = 0.3,
) -> list[dict]:
    """
    Run all queries for a single model/feature configuration.

    Args:
        pipeline: Initialized RAGPipeline with model loaded.
        evaluator: RAGEvaluator with judge configured.
        config: Evaluation configuration.
        queries: Legal queries to evaluate.
        delay_s: Optional delay between judge calls to avoid rate limits.
        min_confidence: Minimum retrieval score to include a chunk.

    Returns:
        List of result dicts with query, scores, and metadata.
    """
    results: list[dict] = []

    for i, lq in enumerate(queries):
        print(f"  [{i + 1}/{len(queries)}] {lq.category}: {lq.query[:60]}...")

        response = pipeline.query(
            lq.query,
            system_prompt=config.system_prompt,
            use_reranking=config.use_reranking,
            use_hybrid=config.use_hybrid,
            use_hyde=config.use_hyde,
            min_confidence=min_confidence,
        )

        context = _build_context(response.sources)

        keyword_hits = sum(1 for kw in lq.expected_keywords if kw.lower() in response.answer.lower())

        judge_scores = evaluator.evaluate_generation(
            query=lq.query,
            context=context,
            answer=response.answer,
        )

        result = {
            "query": lq.query,
            "category": lq.category,
            "description": lq.description,
            "answer": response.answer,
            "keyword_hits": keyword_hits,
            "keyword_total": len(lq.expected_keywords),
            "latency_ms": response.latency_ms,
            "sources_count": len(response.sources),
        }

        for criterion in ("faithfulness", "relevance", "completeness"):
            score_obj: JudgeScore | None = judge_scores.get(criterion)
            if score_obj is not None:
                result[f"{criterion}_score"] = score_obj.score
                result[f"{criterion}_reasoning"] = score_obj.reasoning
            else:
                result[f"{criterion}_score"] = None
                result[f"{criterion}_reasoning"] = None

        results.append(result)

        if delay_s > 0 and i < len(queries) - 1:
            time.sleep(delay_s)

    return results


def _print_header(config_label: str) -> None:
    """
    Print a section header for a configuration.

    Args:
        config_label: The configuration label to display.
    """
    print(f"\n{'=' * 60}")
    print(f"  {config_label}")
    print(f"{'=' * 60}")


def _print_results(results: list[dict], config_label: str) -> None:
    """
    Print formatted results for a single configuration.

    Args:
        results: List of result dicts from _run_configuration.
        config_label: Configuration label for display.
    """
    _print_header(config_label)

    for r in results:
        print(f"\n  [{r['category'].upper()}] {r['description']}")
        print(f"  Query: {r['query'][:80]}...")
        print(f"  Keywords: {r['keyword_hits']}/{r['keyword_total']} hit")
        print(f"  Sources: {r['sources_count']} chunks, {r['latency_ms']:.0f}ms")
        for criterion in ("faithfulness", "relevance", "completeness"):
            score = r.get(f"{criterion}_score")
            reasoning = r.get(f"{criterion}_reasoning", "")
            if score is not None:
                print(f"  {criterion.capitalize()}: {score}/5 — {reasoning}")
            else:
                print(f"  {criterion.capitalize()}: N/A")


def _print_comparison_table(all_results: dict[str, list[dict]]) -> None:
    """
    Print a comparison table across all configurations.

    Args:
        all_results: Dict mapping config label to list of result dicts.
    """
    print(f"\n{'=' * 60}")
    print("  COMPARISON TABLE")
    print(f"{'=' * 60}")

    labels = list(all_results.keys())
    num_queries = len(next(iter(all_results.values())))

    for criterion in ("faithfulness", "relevance", "completeness"):
        print(f"\n  {criterion.upper()}")
        header = f"  {'Query':<50}"
        for label in labels:
            header += f" {label:<15}"
        print(header)
        print(f"  {'-' * 50}", end="")
        for _ in labels:
            print(f" {'-' * 15}", end="")
        print()

        for i in range(num_queries):
            first_results = all_results[labels[0]]
            query_short = first_results[i]["query"][:48]
            row = f"  {query_short:<50}"
            for label in labels:
                score = all_results[label][i].get(f"{criterion}_score")
                if score is not None:
                    row += f" {score:<15}"
                else:
                    row += f" {'N/A':<15}"
            print(row)

    print(f"\n  TOTALS (out of {num_queries * 5} per criterion)")
    row = f"  {'':.<50}"
    for label in labels:
        results = all_results[label]
        total = sum(
            r.get(f"{criterion}_score", 0) or 0
            for r in results
            for criterion in ("faithfulness", "relevance", "completeness")
        )
        row += f" {total}/{num_queries * 15:<13}"
    print(row)


def _filter_configs(configs: Iterable[EvalConfig], labels: str | None) -> list[EvalConfig]:
    """
    Filter evaluation configurations by a comma-separated label list.

    Args:
        configs: All available configurations.
        labels: Comma-separated labels, or None to keep all.

    Returns:
        Filtered list of configurations.
    """
    if not labels:
        return list(configs)

    allowed = {label.strip().lower() for label in labels.split(",")}
    return [c for c in configs if c.label.lower() in allowed]


def _parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments.

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(description="Legal-domain RAG evaluation on the sample court document.")
    parser.add_argument(
        "--judge-backend",
        choices=["ollama", "gemini", "anthropic"],
        default="ollama",
        help="Judge backend to use for scoring (default: ollama).",
    )
    parser.add_argument(
        "--judge-model",
        default="qwen2.5:7b",
        help="Model name for the selected judge backend (default: qwen2.5:7b).",
    )
    parser.add_argument(
        "--configs",
        default=None,
        help="Comma-separated config labels to run (default: all).",
    )
    parser.add_argument(
        "--judge-delay",
        type=float,
        default=0.0,
        help="Seconds to sleep between judge calls to avoid rate limits.",
    )
    return parser.parse_args()


def main() -> int:
    """
    CLI entry point for legal domain RAG evaluation.

    Returns:
        Exit code (0 on success, 1 on failure).
    """
    args = _parse_args()

    print("=" * 60)
    print("RAG-404 Legal Domain Evaluation")
    print("=" * 60)

    # Check document
    print("\n[1/4] Checking court document...")
    if not COURT_PDF.exists():
        print(f"  ERROR: {COURT_PDF} not found")
        return 1
    print(f"  Found {COURT_PDF}")

    # Initialize judge
    print(f"\n[2/4] Initializing {args.judge_backend} judge...")
    judge = create_judge(
        backend=args.judge_backend,
        config={"model": args.judge_model},
    )
    print(f"  Judge: {judge.backend_name} / {judge.model_name}")
    healthy = judge.health_check()
    print(f"  Health check: {'OK' if healthy else 'FAILED'}")
    if not healthy:
        print("  ERROR: Judge health check failed. For Ollama, ensure the model is pulled: ollama pull qwen2.5:7b")
        return 1

    model_cfg = get_model_config()
    eval_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {})
    eval_cfg["enabled"] = True
    evaluator = RAGEvaluator(config=eval_cfg)
    evaluator._judge = judge

    # Run configurations
    print("\n[3/4] Running evaluations...")
    all_results: dict[str, list[dict]] = {}
    selected_configs = _filter_configs(CONFIGURATIONS, args.configs)

    if not selected_configs:
        print("  ERROR: No configurations matched --configs")
        return 1

    for config in selected_configs:
        print(f"\n  Setting up: {config.label} (model={config.model_name})")

        llm_client = create_client(backend="ollama")
        llm_client.load_model(config.model_name)
        embedding_client = LocalEmbeddingClient()
        pipeline = RAGPipeline(
            llm_client=llm_client,
            embedding_client=embedding_client,
            chunk_strategy=config.chunk_strategy,
        )

        print("  Ingesting court document...")
        ingest_result = pipeline.ingest(str(COURT_PDF))
        chunks = getattr(ingest_result, "chunks_created", None)
        if chunks is None:
            chunks = ingest_result.get("chunks_created", 0)
        print(f"    {COURT_PDF.name}: {chunks} chunks")

        results = _run_configuration(
            pipeline,
            evaluator,
            config,
            LEGAL_QUERIES,
            delay_s=args.judge_delay,
        )
        all_results[config.label] = results
        _print_results(results, config.label)

        llm_client.unload_model()

    # Comparison
    print("\n[4/4] Generating comparison...")
    _print_comparison_table(all_results)

    print(f"\n{'=' * 60}")
    print("  Evaluation complete.")
    print(f"{'=' * 60}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
