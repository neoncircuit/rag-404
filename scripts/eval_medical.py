"""
Medical domain RAG evaluation script.

Runs evaluation of the RAG pipeline on public domain medical documents,
comparing model and feature configurations. Uses an LLM-as-a-judge for scoring
on faithfulness, relevance, and completeness (1-5 scale).

The default judge is the local Ollama backend so the run stays fully offline
and privacy-first. Cloud judges (Gemini, Anthropic) are available via CLI flags
for users who explicitly opt in.

Downloads are handled by scripts/download_test_docs.py. Run that first.

Usage:
    python scripts/download_test_docs.py   # download medical documents
    python scripts/eval_medical.py          # run evaluation (Ollama judge)
    python scripts/eval_medical.py --judge-backend gemini --judge-model gemini-2.5-flash
    python scripts/eval_medical.py --configs "Qwen Basic"
"""

from __future__ import annotations

import argparse
import sys
import time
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

TEST_DOC_DIR = Path("data/test_documents")

# Medical documents to ingest (downloaded by download_test_docs.py)
MEDICAL_DOCS: list[str] = [
    "medical_cdc_opioid_prescribing.txt",
    "medical_cdc_antibiotic_resistance.txt",
]


@dataclass
class MedicalQuery:
    """
    A medical domain evaluation query.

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


MEDICAL_QUERIES: list[MedicalQuery] = [
    # Treatment protocols
    MedicalQuery(
        query="What are the key recommendations for prescribing opioids for chronic pain?",
        category="treatment",
        expected_keywords=["lowest effective dose", "immediate-release", "three days"],
        description="Tests treatment protocol retrieval from opioid guideline",
    ),
    MedicalQuery(
        query="What is the recommended starting dosage for opioid-naive patients?",
        category="treatment",
        expected_keywords=["lowest effective", "morphine", "50"],
        description="Tests numerical dosing retrieval",
    ),
    MedicalQuery(
        query="What risk assessment should be done before starting opioid therapy?",
        category="treatment",
        expected_keywords=["risk", "assess", "history", "substance"],
        description="Tests risk assessment protocol retrieval",
    ),
    # Clinical findings
    MedicalQuery(
        query="Which pathogens are classified as urgent antibiotic resistance threats?",
        category="findings",
        expected_keywords=["Clostridioides", "Carbapenem-resistant", "Neisseria"],
        description="Tests pathogen classification retrieval",
    ),
    MedicalQuery(
        query="How many antibiotic-resistant infections occur annually in the US?",
        category="findings",
        expected_keywords=["2.8 million", "35,000"],
        description="Tests statistical data retrieval",
    ),
    MedicalQuery(
        query="What are the main mechanisms of antibiotic resistance?",
        category="findings",
        expected_keywords=["resistance", "mechanism"],
        description="Tests mechanism description retrieval",
    ),
    # Guideline summaries
    MedicalQuery(
        query="Summarize the key recommendations from the opioid prescribing guideline",
        category="summary",
        expected_keywords=["nonpharmacologic", "nonopioid", "prescribe"],
        description="Tests comprehensive guideline synthesis",
    ),
    MedicalQuery(
        query="What actions does CDC recommend to combat antibiotic resistance?",
        category="summary",
        expected_keywords=["prevent", "infection", "antibiotic", "stewardship"],
        description="Tests action-oriented recommendation retrieval",
    ),
    MedicalQuery(
        query="What is the relationship between opioid dosage and overdose risk?",
        category="summary",
        expected_keywords=["dose", "risk", "overdose", "higher"],
        description="Tests risk-benefit relationship retrieval across document sections",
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
        use_reranking: Enable cross-encoder reranking.
        use_hybrid: Enable hybrid search (BM25 + dense).
        use_hyde: Enable HyDE query expansion.
    """

    label: str
    model_name: str
    chunk_strategy: str = "sentences"
    use_reranking: bool = False
    use_hybrid: bool = False
    use_hyde: bool = False


CONFIGURATIONS: list[EvalConfig] = [
    EvalConfig("Qwen Basic", "qwen2.5:7b"),
    EvalConfig(
        "Qwen Full",
        "qwen2.5:7b",
        chunk_strategy="recursive",
        use_reranking=True,
        use_hybrid=True,
        use_hyde=True,
    ),
]


def _check_documents() -> list[Path]:
    """
    Verify that medical test documents exist.

    Returns:
        List of paths to available medical documents.

    Raises:
        FileNotFoundError: If no medical documents are found.
    """
    paths: list[Path] = []
    for name in MEDICAL_DOCS:
        p = TEST_DOC_DIR / name
        if p.exists():
            paths.append(p)
        else:
            print(f"  WARNING: {p} not found")

    if not paths:
        raise FileNotFoundError("No medical documents found. Run: python scripts/download_test_docs.py")
    return paths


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
    queries: list[MedicalQuery],
    delay_s: float = 2.0,
) -> list[dict]:
    """
    Run all queries for a single model/feature configuration.

    Args:
        pipeline: Initialized RAGPipeline with model loaded.
        evaluator: RAGEvaluator with judge configured.
        config: Evaluation configuration.
        queries: Medical queries to evaluate.
        delay_s: Optional delay between judge calls to avoid rate limits.

    Returns:
        List of result dicts with query, scores, and metadata.
    """
    results: list[dict] = []

    for i, mq in enumerate(queries):
        print(f"  [{i + 1}/{len(queries)}] {mq.category}: {mq.query[:60]}...")

        response = pipeline.query(
            mq.query,
            system_prompt="medical",
            use_reranking=config.use_reranking,
            use_hybrid=config.use_hybrid,
            use_hyde=config.use_hyde,
        )

        context = _build_context(response.sources)

        # Check keyword hits
        keyword_hits = sum(1 for kw in mq.expected_keywords if kw.lower() in response.answer.lower())

        # Score with judge
        judge_scores = evaluator.evaluate_generation(
            query=mq.query,
            context=context,
            answer=response.answer,
        )

        result = {
            "query": mq.query,
            "category": mq.category,
            "description": mq.description,
            "answer": response.answer,
            "keyword_hits": keyword_hits,
            "keyword_total": len(mq.expected_keywords),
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

        # Rate limit backoff between judge calls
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

        num_queries = len(next(iter(all_results.values())))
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

    # Totals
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


def _filter_configs(configs: list[EvalConfig], labels: str | None) -> list[EvalConfig]:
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
    parser = argparse.ArgumentParser(description="Medical-domain RAG evaluation on CDC public domain documents.")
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
        default=2.0,
        help="Seconds to sleep between judge calls to avoid rate limits (default: 2.0).",
    )
    return parser.parse_args()


def main() -> int:
    """
    CLI entry point for medical domain RAG evaluation.

    Returns:
        Exit code (0 on success, 1 on failure).
    """
    args = _parse_args()

    print("=" * 60)
    print("RAG-404 Medical Domain Evaluation")
    print("=" * 60)

    # Check documents
    print("\n[1/4] Checking medical documents...")
    doc_paths = _check_documents()
    print(f"  Found {len(doc_paths)} document(s)")

    # Initialize judge directly (bypass RAGEvaluator config reading)
    print(f"\n[2/4] Initializing {args.judge_backend} judge...")
    judge = create_judge(
        backend=args.judge_backend,
        config={"model": args.judge_model},
    )

    print(f"  Judge: {judge.backend_name} / {judge.model_name}")
    healthy = judge.health_check()
    print(f"  Health check: {'OK' if healthy else 'FAILED'}")
    if not healthy:
        if args.judge_backend == "ollama":
            print("  ERROR: Judge health check failed. For Ollama, ensure the model is pulled: ollama pull qwen2.5:7b")
        else:
            print("  ERROR: Judge health check failed. Check API key and connectivity.")
        return 1

    # Build evaluator with the judge injected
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

        # Create pipeline for this config
        llm_client = create_client(backend="ollama")
        llm_client.load_model(config.model_name)
        embedding_client = LocalEmbeddingClient()
        pipeline = RAGPipeline(
            llm_client=llm_client,
            embedding_client=embedding_client,
            chunk_strategy=config.chunk_strategy,
        )

        # Ingest documents
        print("  Ingesting documents...")
        for doc_path in doc_paths:
            result = pipeline.ingest(str(doc_path))
            chunks = getattr(result, "chunks_created", 0)
            print(f"    {doc_path.name}: {chunks} chunks")

        # Run queries
        results = _run_configuration(
            pipeline,
            evaluator,
            config,
            MEDICAL_QUERIES,
            delay_s=args.judge_delay,
        )
        all_results[config.label] = results
        _print_results(results, config.label)

        # Unload model to free VRAM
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
