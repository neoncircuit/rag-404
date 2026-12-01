"""
Integration tests for the legal-domain evaluation script.

These tests exercise the real PDF loader and RAG pipeline, but mock the
LLM and embedding clients so they do not require a running Ollama instance.
They are marked as integration tests because they touch the filesystem and
Chroma vector store.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import eval_legal as legal_eval  # noqa: E402

from src.eval.data_models import JudgeScore  # noqa: E402
from src.rag.evaluator import RAGEvaluator  # noqa: E402
from src.rag.pipeline import RAGPipeline  # noqa: E402
from src.rag.vectorstore import ChromaVectorStore  # noqa: E402


@pytest.fixture
def mock_llm():
    """
    Mock LLM client that returns deterministic answers.
    """
    llm = MagicMock()
    llm.model_loaded = True
    llm.model_name = "mock-llm"
    llm.generate.return_value = "The plaintiff was Pang Koi Fa and the defendant was Lim Djoe Phing."
    llm.generate_stream.return_value = iter(["Mocked ", "answer."])
    llm.count_tokens.return_value = 10
    return llm


@pytest.fixture
def mock_embedding():
    """
    Mock embedding client that returns deterministic 384-dim vectors.
    """
    emb = MagicMock()
    emb.model_loaded = True
    emb.model_name = "mock-embedding"

    np.random.seed(42)

    def mock_embed_docs(texts, batch_size=32):
        return np.random.randn(len(texts), 384).tolist()

    def mock_embed_query(text):
        return np.random.randn(384).tolist()

    emb.embed_documents.side_effect = mock_embed_docs
    emb.embed_query.side_effect = mock_embed_query
    emb.get_embedding_dimension.return_value = 384
    return emb


@pytest.fixture
def mock_judge():
    """
    Mock judge that returns a fixed score for every criterion.
    """
    judge = MagicMock()
    judge.backend_name = "mock"
    judge.model_name = "mock-judge"
    judge.health_check.return_value = True
    judge.score.return_value = JudgeScore(
        score=4.0,
        reasoning="Mocked evaluation score.",
        raw_response="4 - Mocked evaluation score.",
    )
    return judge


@pytest.fixture
def pipeline(mock_llm, mock_embedding, tmp_path):
    """
    Build a RAGPipeline backed by a temporary Chroma store.
    """
    store = ChromaVectorStore(
        persist_directory=str(tmp_path / "chroma"),
        collection_name="test-legal-eval",
    )
    return RAGPipeline(
        llm_client=mock_llm,
        embedding_client=mock_embedding,
        vectorstore=store,
    )


@pytest.mark.integration
def test_eval_legal_runs_subset_of_queries(pipeline, mock_judge):
    """
    Ingest the court document sample and run a subset of legal queries.

    Verifies that the evaluation harness produces scores for every criterion
    without requiring a live LLM or judge backend.
    """
    court_pdf = legal_eval.COURT_PDF
    assert court_pdf.exists(), f"Sample court document not found: {court_pdf}"

    ingest_result = pipeline.ingest(str(court_pdf))
    chunks_created = getattr(ingest_result, "chunks_created", None)
    if chunks_created is None:
        chunks_created = ingest_result.get("chunks_created", 0)
    assert chunks_created > 0, "Expected at least one chunk after ingestion"

    evaluator = RAGEvaluator(config={"enabled": False})
    evaluator._judge = mock_judge

    subset = legal_eval.LEGAL_QUERIES[:2]
    config = legal_eval.EvalConfig(
        label="Test Basic",
        model_name="mock-model",
    )

    results = legal_eval._run_configuration(
        pipeline=pipeline,
        evaluator=evaluator,
        config=config,
        queries=subset,
        min_confidence=0.0,
    )

    assert len(results) == len(subset)
    for result in results:
        assert "query" in result
        assert "answer" in result
        assert result["sources_count"] > 0
        for criterion in ("faithfulness", "relevance", "completeness"):
            score_key = f"{criterion}_score"
            reasoning_key = f"{criterion}_reasoning"
            assert result[score_key] == 4.0
            assert "Mocked" in result[reasoning_key]


@pytest.mark.integration
def test_eval_legal_keyword_hits(pipeline, mock_judge):
    """
    Verify keyword-hit counting works for a known answer.
    """
    court_pdf = legal_eval.COURT_PDF
    pipeline.ingest(str(court_pdf))

    evaluator = RAGEvaluator(config={"enabled": False})
    evaluator._judge = mock_judge

    query = legal_eval.LegalQuery(
        query="Who are the parties?",
        category="entity",
        expected_keywords=["Pang Koi Fa", "Lim Djoe Phing"],
    )

    pipeline._llm.generate.return_value = "The plaintiff Pang Koi Fa sued the defendant Lim Djoe Phing."

    config = legal_eval.EvalConfig(label="Test Keywords", model_name="mock-model")
    results = legal_eval._run_configuration(
        pipeline=pipeline,
        evaluator=evaluator,
        config=config,
        queries=[query],
        min_confidence=0.0,
    )

    assert len(results) == 1
    assert results[0]["keyword_hits"] == 2
    assert results[0]["keyword_total"] == 2
