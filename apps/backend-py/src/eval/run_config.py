"""Run one evaluation configuration in its own temporary vector store."""

from __future__ import annotations

import tempfile
from pathlib import Path

from config import get_model_config
from src.eval.data_models import JUDGE_CRITERIA
from src.eval.page_metrics import TOP_K
from src.eval.question import run_question
from src.eval.reporter import aggregate_questions
from src.handlers import EvaluationError
from src.rag.evaluator import RAGEvaluator
from src.rag.reranker import CrossEncoderReranker

MIN_CONFIDENCE = 0.3
CONFIGURATIONS: dict[str, dict] = {
    "basic": {
        "chunk_strategy": "sentences",
        "use_reranking": False,
        "use_hybrid": False,
        "use_hyde": False,
        "min_confidence": MIN_CONFIDENCE,
    },
    "full": {
        "chunk_strategy": "recursive",
        "use_reranking": True,
        "use_hybrid": True,
        "use_hyde": True,
        "min_confidence": MIN_CONFIDENCE,
    },
}


# Section of ``security`` and its key
SECURITY_SWITCHES = (
    ("query", "refuse_injection"),
    ("retrieval", "remove_instructions"),
    ("context_assembly", "sandwich_instructions"),
)


def _config_switches() -> dict[str, bool]:
    """
    Read the switches that change answers but are not part of a configuration, so results files show them.
    """
    config = get_model_config()
    security = config.get("security", {})
    is_on = security.get("enabled", True)
    switches = {
        key: bool(is_on and (security.get(section) or {}).get(key, False)) for section, key in SECURITY_SWITCHES
    }
    pdf = config.get("ingestion", {}).get("pdf") or {}
    advanced = config.get("advanced_rag", {})
    return {
        **switches,
        "footnote_detection": bool(pdf.get("footnote_detection", False)),
        **{
            key: bool((advanced.get(key) or {}).get("enabled", False))
            for key in ("document_marks", "named_documents", "document_overview")
        },
    }


def build_pipeline(settings: dict, persist_dir: str, generation_model: str):
    """
    Build a real pipeline on an isolated store.

    Args:
        settings: Configuration settings.
        persist_dir: Temporary directory for the vector store.
        generation_model: Ollama model that writes the answers.

    Returns:
        RAGPipeline with MLflow disabled, so queries do not create nested runs.

    Raises:
        EvaluationError: If reranking is requested but its model cannot load.
    """
    from src.llm.embedding_client import LocalEmbeddingClient
    from src.llm.utils import create_client
    from src.rag.pipeline import RAGPipeline
    from src.rag.vectorstore import ChromaVectorStore
    from src.utils.mlflow_client import MLflowClient

    # The pipeline skips reranking silently when the model is missing, which would mislabel the results
    if settings["use_reranking"] and not CrossEncoderReranker().ensure_loaded():
        raise EvaluationError("pipeline setup", "the reranker model could not be loaded (first use downloads it)")

    llm = create_client("ollama")
    llm.load_model(generation_model)
    return RAGPipeline(
        llm_client=llm,
        embedding_client=LocalEmbeddingClient(),
        vectorstore=ChromaVectorStore(persist_directory=persist_dir, collection_name="eval_config"),
        chunk_strategy=settings["chunk_strategy"],
        mlflow_client=MLflowClient(enabled=False),
    )


def _ingest(pipeline, sources: list[Path]) -> int:
    """
    Ingest every source document.

    Args:
        pipeline: Pipeline to ingest into.
        sources: Document paths.

    Returns:
        Total number of chunks created.

    Raises:
        EvaluationError: If a document produced no chunks.
    """
    total = 0
    for source in sources:
        created = pipeline.ingest(str(source)).chunks_created
        if not created:
            raise EvaluationError("ingest", f"{source.name} produced no chunks")
        total += created
    return total


def run_configuration(
    name: str,
    rows: list[dict],
    judge,
    model: str,
    domain: str,
    sources: list[Path],
    pipeline_factory=None,
) -> dict:
    """
    Run one configuration over the golden rows.

    Args:
        name: Key in ``CONFIGURATIONS``.
        rows: Golden set rows to ask.
        judge: Judge backend.
        model: Ollama model that writes the answers.
        domain: "legal" or "medical"; also the system prompt key.
        sources: Documents to ingest.
        pipeline_factory: Replacement for ``build_pipeline`` in tests.

    Returns:
        Configuration block for the results JSON.
    """
    settings = {**CONFIGURATIONS[name], **_config_switches()}
    if settings["use_reranking"]:
        settings = {**settings, "rerank_candidates": CrossEncoderReranker().candidate_count(TOP_K)}
    evaluation = get_model_config()["advanced_rag"]["evaluation"]
    criteria = dict.fromkeys(JUDGE_CRITERIA, True)
    evaluator = RAGEvaluator(config={"enabled": True, "k": TOP_K, "scoring_criteria": criteria}, judge=judge)
    # Windows can keep Chroma's files locked until the process exits
    with tempfile.TemporaryDirectory(prefix=f"rag404-{name}-", ignore_cleanup_errors=True) as persist_dir:
        pipeline = (pipeline_factory or build_pipeline)(settings, persist_dir, model)
        chunks = _ingest(pipeline, sources)
        questions = [
            run_question(pipeline, evaluator, row, settings, domain, evaluation["refusal_phrases"]) for row in rows
        ]
    return {
        "name": name,
        "settings": settings,
        "mlflow_run_id": None,
        "chunks": chunks,
        "aggregates": aggregate_questions(questions),
        "judge_failures": sum(
            entry["error"] is not None for question in questions for entry in question["judge"].values()
        ),
        "errors": [{"id": q["id"], "error": q["error"]} for q in questions if q["error"] is not None],
        "questions": questions,
    }
