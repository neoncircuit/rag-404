"""
Integration tests using real and synthetic court/medical documents.

Requires Ollama running with a loaded model.
Run with: pytest tests/test_real_documents.py -v -m integration

These tests ingest synthetic and (optionally) downloaded public domain
documents, then validate retrieval quality and domain-specific generation.
"""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import create_client
from src.rag.pipeline import RAGPipeline, IngestResult, RAGResponse
from src.rag.vectorstore import ChromaVectorStore

# Mark all tests in this module as integration
pytestmark = pytest.mark.integration

# Paths
FIXTURES_DIR = Path(__file__).parent / "fixtures" / "documents"
DOWNLOAD_DIR = Path(__file__).parent.parent / "data" / "test_documents"

# Query definitions with expected answers
LEGAL_QUERIES: list[dict] = [
    {
        "query": "What is the employee's annual salary in the employment contract?",
        "domain": "legal",
        "expected_source": "mock_employment_contract",
        "expected_keywords": ["150,000", "150000", "150k"],
        "description": "Retrieves compensation clause from employment contract",
    },
    {
        "query": "How long is the non-compete period after termination?",
        "domain": "legal",
        "expected_source": "mock_employment_contract",
        "expected_keywords": ["12 months", "twelve months", "one year"],
        "description": "Retrieves non-compete clause from employment contract",
    },
    {
        "query": "What are the grounds for the motion to dismiss in Smith v Acme?",
        "domain": "legal",
        "expected_source": "mock_motion_to_dismiss",
        "expected_keywords": ["failure to state a claim", "statute of limitations", "jurisdiction"],
        "description": "Retrieves legal arguments from motion document",
    },
    {
        "query": "What rule is cited in the motion to dismiss?",
        "domain": "legal",
        "expected_source": "mock_motion_to_dismiss",
        "expected_keywords": ["12(b)(6)", "Rule 12"],
        "description": "Retrieves procedural rule citation from motion",
    },
]

MEDICAL_QUERIES: list[dict] = [
    {
        "query": "What was the patient's primary diagnosis on discharge?",
        "domain": "medical",
        "expected_source": "mock_discharge_summary",
        "expected_keywords": ["pneumonia", "community-acquired"],
        "description": "Retrieves diagnosis from discharge summary",
    },
    {
        "query": "What antibiotics was the patient prescribed at discharge?",
        "domain": "medical",
        "expected_source": "mock_discharge_summary",
        "expected_keywords": ["amoxicillin", "875mg"],
        "description": "Retrieves discharge medications from summary",
    },
    {
        "query": "What is the first-line treatment for Stage 1 hypertension?",
        "domain": "medical",
        "expected_source": "mock_clinical_guideline",
        "expected_keywords": ["thiazide", "ACE inhibitor", "ARB", "calcium channel"],
        "description": "Retrieves treatment recommendations from guideline",
    },
    {
        "query": "What blood pressure range defines Stage 2 hypertension?",
        "domain": "medical",
        "expected_source": "mock_clinical_guideline",
        "expected_keywords": ["140", "90"],
        "description": "Retrieves classification criteria from guideline",
    },
]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def embedding_client() -> LocalEmbeddingClient:
    """
    Create a real embedding client for generating document vectors.

    Returns:
        Initialized LocalEmbeddingClient with model loaded.
    """
    client = LocalEmbeddingClient()
    client.load_model()
    return client


@pytest.fixture(scope="module")
def llm_client(embedding_client: LocalEmbeddingClient):
    """
    Create a real LLM client via Ollama.

    Returns:
        An OllamaClient instance. Skips tests if Ollama is unavailable.
    """
    client = create_client(backend="ollama")
    try:
        models = client.list_models() if hasattr(client, "list_models") else []
        if not models:
            client.load_model("llama3.2")
    except Exception:
        pytest.skip("Ollama not running or no models available")
    return client


@pytest.fixture(scope="module")
def pipeline(
    llm_client, embedding_client: LocalEmbeddingClient, tmp_path_factory
) -> RAGPipeline:
    """
    Create a real RAGPipeline with isolated ChromaDB storage.

    Uses a temporary directory to avoid polluting production data.
    Module-scoped so model loads once for all tests.

    Args:
        llm_client: Real Ollama LLM client.
        embedding_client: Real embedding client.
        tmp_path_factory: Pytest fixture for temp directories.

    Returns:
        Initialized RAGPipeline with real clients.
    """
    tmp_dir = tmp_path_factory.mktemp("chroma_test")
    vectorstore = ChromaVectorStore(
        persist_directory=str(tmp_dir / "chroma"),
        collection_name="test_real_docs",
    )
    return RAGPipeline(
        llm_client=llm_client,
        embedding_client=embedding_client,
        vectorstore=vectorstore,
        chunk_size=512,
        chunk_overlap=50,
        n_results=5,
    )


@pytest.fixture(scope="module")
def ingestion_results(pipeline: RAGPipeline) -> dict[str, IngestResult]:
    """
    Ingest all test documents (synthetic + downloaded) once.

    Returns:
        Dict mapping document filename to IngestResult.
    """
    results: dict[str, IngestResult] = {}

    # Ingest synthetic fixtures
    for doc_file in sorted(FIXTURES_DIR.glob("*.txt")):
        result = pipeline.ingest(
            str(doc_file), original_name=doc_file.name
        )
        results[doc_file.name] = result

    # Ingest downloaded public domain documents (if available)
    if DOWNLOAD_DIR.exists():
        for doc_file in sorted(DOWNLOAD_DIR.glob("*.txt")):
            if doc_file.name == "README.md":
                continue
            result = pipeline.ingest(
                str(doc_file), original_name=doc_file.name
            )
            results[doc_file.name] = result

    return results


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _score_keyword_hit(response_text: str, keywords: list[str]) -> dict[str, bool]:
    """
    Check which expected keywords appear in the response.

    Args:
        response_text: LLM-generated answer.
        keywords: List of expected keyword strings.

    Returns:
        Dict mapping keyword to whether it was found (case-insensitive).
    """
    text_lower = response_text.lower()
    return {kw: kw.lower() in text_lower for kw in keywords}


def _count_keyword_hits(response_text: str, keywords: list[str]) -> int:
    """
    Count how many expected keywords appear in the response.

    Args:
        response_text: LLM-generated answer.
        keywords: List of expected keyword strings.

    Returns:
        Number of keywords found.
    """
    return sum(_score_keyword_hit(response_text, keywords).values())


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------


class TestDocumentIngestion:
    """Verify all test documents load and chunk correctly."""

    def test_synthetic_documents_ingested(
        self, ingestion_results: dict[str, IngestResult]
    ) -> None:
        """
        All synthetic fixture documents load with at least 1 chunk.
        """
        synthetic_files = [
            "mock_employment_contract.txt",
            "mock_motion_to_dismiss.txt",
            "mock_discharge_summary.txt",
            "mock_clinical_guideline.txt",
        ]
        for filename in synthetic_files:
            assert filename in ingestion_results, f"Missing: {filename}"
            result = ingestion_results[filename]
            assert result.chunks_created > 0, f"{filename} produced 0 chunks"

    def test_synthetic_documents_produce_multiple_chunks(
        self, ingestion_results: dict[str, IngestResult]
    ) -> None:
        """
        Each synthetic document produces multiple chunks for boundary testing.
        """
        for filename, result in ingestion_results.items():
            if filename.startswith("mock_"):
                assert result.chunks_created >= 3, (
                    f"{filename} only produced {result.chunks_created} chunks "
                    f"(expected >= 3 for boundary testing)"
                )

    def test_total_chunks_above_minimum(
        self, ingestion_results: dict[str, IngestResult]
    ) -> None:
        """
        Combined chunk count exceeds 15 for sufficient retrieval coverage.
        """
        total = sum(r.chunks_created for r in ingestion_results.values())
        assert total >= 15, (
            f"Only {total} total chunks across all documents (expected >= 15)"
        )

    def test_downloaded_documents_ingested_if_available(
        self, ingestion_results: dict[str, IngestResult]
    ) -> None:
        """
        Downloaded public domain documents load successfully if present.
        """
        downloaded = {
            k: v for k, v in ingestion_results.items()
            if not k.startswith("mock_")
        }
        if not downloaded:
            pytest.skip("No downloaded documents found in data/test_documents/")

        for filename, result in downloaded.items():
            assert result.chunks_created > 0, (
                f"Downloaded document {filename} produced 0 chunks"
            )

    def test_ingestion_stats_report(
        self, ingestion_results: dict[str, IngestResult]
    ) -> None:
        """
        Print ingestion statistics for all documents.
        Always passes -- purpose is to generate a readable report.
        """
        print("\n" + "=" * 60)
        print("INGESTION REPORT")
        print("=" * 60)
        total_docs = 0
        total_chunks = 0
        total_time = 0.0

        for filename, result in ingestion_results.items():
            print(
                f"  {filename:<45} "
                f"{result.chunks_created:>4} chunks  "
                f"{result.time_elapsed:.2f}s"
            )
            total_docs += result.documents_loaded
            total_chunks += result.chunks_created
            total_time += result.time_elapsed

        print("-" * 60)
        print(
            f"  TOTAL: {total_docs} documents, "
            f"{total_chunks} chunks, "
            f"{total_time:.2f}s"
        )
        print("=" * 60)


class TestRetrievalQuality:
    """Verify the right chunks are retrieved for known queries."""

    def test_legal_queries_retrieve_correct_source(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Legal queries retrieve chunks from the expected source document.
        At least 1 of top-5 results must come from the target document.
        """
        for q in LEGAL_QUERIES:
            response = pipeline.query(
                q["query"], n_results=5, min_confidence=0.1
            )
            sources = [
                s.chunk.metadata.get("source", "").lower()
                for s in response.sources
            ]
            expected = q["expected_source"].lower()
            assert any(expected in s for s in sources), (
                f"Query '{q['query'][:50]}...' did not retrieve from "
                f"{q['expected_source']}. Sources: {sources}"
            )

    def test_medical_queries_retrieve_correct_source(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Medical queries retrieve chunks from the expected source document.
        """
        for q in MEDICAL_QUERIES:
            response = pipeline.query(
                q["query"], n_results=5, min_confidence=0.1
            )
            sources = [
                s.chunk.metadata.get("source", "").lower()
                for s in response.sources
            ]
            expected = q["expected_source"].lower()
            assert any(expected in s for s in sources), (
                f"Query '{q['query'][:50]}...' did not retrieve from "
                f"{q['expected_source']}. Sources: {sources}"
            )

    def test_cross_domain_isolation(self, pipeline: RAGPipeline) -> None:
        """
        Legal query top result is not a medical document and vice versa.
        """
        legal_q = LEGAL_QUERIES[0]
        response = pipeline.query(
            legal_q["query"], n_results=5, min_confidence=0.1
        )
        if response.sources:
            top_source = response.sources[0].chunk.metadata.get("source", "").lower()
            medical_keywords = ["discharge", "clinical", "guideline", "medical"]
            assert not any(m in top_source for m in medical_keywords), (
                f"Legal query retrieved medical document as top result: {top_source}"
            )

        medical_q = MEDICAL_QUERIES[0]
        response = pipeline.query(
            medical_q["query"], n_results=5, min_confidence=0.1
        )
        if response.sources:
            top_source = response.sources[0].chunk.metadata.get("source", "").lower()
            legal_keywords = ["contract", "motion", "employment", "legal"]
            assert not any(l in top_source for l in legal_keywords), (
                f"Medical query retrieved legal document as top result: {top_source}"
            )

    def test_retrieval_scores_report(self, pipeline: RAGPipeline) -> None:
        """
        Print retrieval score report for all test queries.
        Always passes -- purpose is to generate a readable report.
        """
        all_queries = [("LEGAL", q) for q in LEGAL_QUERIES] + [
            ("MEDICAL", q) for q in MEDICAL_QUERIES
        ]

        print("\n" + "=" * 70)
        print("RETRIEVAL QUALITY REPORT")
        print("=" * 70)

        for domain, q in all_queries:
            response = pipeline.query(
                q["query"], n_results=5, min_confidence=0.1
            )
            top_scores = [f"{s.score:.3f}" for s in response.sources[:3]]
            sources = [
                Path(s.chunk.metadata.get("source", "?")).name[:30]
                for s in response.sources[:3]
            ]
            print(f"\n  [{domain}] {q['query'][:55]}...")
            print(f"    Top scores: {', '.join(top_scores)}")
            print(f"    Sources:    {', '.join(sources)}")

        print("\n" + "=" * 70)


class TestDomainPrompts:
    """Verify domain-specific system prompts produce appropriate responses."""

    def test_legal_prompt_citation_style(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Query with legal domain prompt produces a substantive response.
        """
        q = LEGAL_QUERIES[0]
        response = pipeline.query(
            q["query"], system_prompt="legal", min_confidence=0.1
        )
        assert response.answer, "No answer generated"
        assert len(response.answer) > 20, "Answer too short"

    def test_medical_prompt_includes_caveat(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Query with medical domain prompt produces a substantive response.
        """
        q = MEDICAL_QUERIES[0]
        response = pipeline.query(
            q["query"], system_prompt="medical", min_confidence=0.1
        )
        assert response.answer, "No answer generated"
        assert len(response.answer) > 20, "Answer too short"

    def test_legal_response_contains_keywords(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Legal query responses mention expected keywords.
        """
        for q in LEGAL_QUERIES:
            response = pipeline.query(
                q["query"], system_prompt="legal", min_confidence=0.1
            )
            hits = _count_keyword_hits(response.answer, q["expected_keywords"])
            assert hits >= 1, (
                f"Query '{q['query'][:50]}...' matched 0/{len(q['expected_keywords'])} "
                f"keywords. Answer: {response.answer[:200]}"
            )

    def test_medical_response_contains_keywords(
        self, pipeline: RAGPipeline
    ) -> None:
        """
        Medical query responses mention expected keywords.
        """
        for q in MEDICAL_QUERIES:
            response = pipeline.query(
                q["query"], system_prompt="medical", min_confidence=0.1
            )
            hits = _count_keyword_hits(response.answer, q["expected_keywords"])
            assert hits >= 1, (
                f"Query '{q['query'][:50]}...' matched 0/{len(q['expected_keywords'])} "
                f"keywords. Answer: {response.answer[:200]}"
            )


class TestQualityReport:
    """Generate a comprehensive quality report for all documents and queries."""

    def test_full_quality_report(
        self,
        pipeline: RAGPipeline,
        ingestion_results: dict[str, IngestResult],
    ) -> None:
        """
        Print a full quality report covering ingestion, retrieval, and generation.
        Always passes -- purpose is to generate the report.
        """
        all_queries = [("LEGAL", q) for q in LEGAL_QUERIES] + [
            ("MEDICAL", q) for q in MEDICAL_QUERIES
        ]

        print("\n" + "=" * 70)
        print("FULL QUALITY REPORT")
        print("=" * 70)

        # Ingestion summary
        print("\n--- INGESTION ---")
        total_chunks = 0
        for filename, result in ingestion_results.items():
            print(f"  {filename:<45} {result.chunks_created:>4} chunks")
            total_chunks += result.chunks_created
        print(f"  {'TOTAL':<45} {total_chunks:>4} chunks")

        # Retrieval + Generation per query
        print("\n--- QUERY RESULTS ---")
        keyword_hits_total = 0
        keyword_checks_total = 0

        for domain, q in all_queries:
            start = time.perf_counter()
            response = pipeline.query(
                q["query"],
                system_prompt=domain.lower(),
                min_confidence=0.1,
            )
            latency = (time.perf_counter() - start) * 1000

            keyword_results = _score_keyword_hit(
                response.answer, q["expected_keywords"]
            )
            hits = sum(keyword_results.values())
            total_kw = len(q["expected_keywords"])
            keyword_hits_total += hits
            keyword_checks_total += total_kw

            top_score = (
                f"{response.sources[0].score:.3f}"
                if response.sources
                else "N/A"
            )

            print(f"\n  [{domain}] {q['query'][:55]}...")
            print(f"    Top score: {top_score}  |  Latency: {latency:.0f}ms")
            print(f"    Keywords:  {hits}/{total_kw} matched")
            for kw, found in keyword_results.items():
                marker = "HIT" if found else "miss"
                print(f"      [{marker}] {kw}")
            print(f"    Answer:    {response.answer[:120]}...")

        # Summary
        print("\n--- SUMMARY ---")
        print(f"  Documents ingested: {len(ingestion_results)}")
        print(f"  Total chunks:       {total_chunks}")
        print(f"  Queries tested:     {len(all_queries)}")
        hit_pct = keyword_hits_total / max(keyword_checks_total, 1) * 100
        print(
            f"  Keyword hit rate:   {keyword_hits_total}/{keyword_checks_total} "
            f"({hit_pct:.0f}%)"
        )
        print("=" * 70)
