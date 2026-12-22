"""
Module 4 Demo: Complete RAG Pipeline.

Full end-to-end demo: ingest documents, query, and get cited answers.
Run with: python examples/rag_pipeline_demo.py
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_model_config
from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import create_client
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore

# Sample documents for the demo
SAMPLE_DOCS = {
    "hipaa_overview.txt": """
The Health Insurance Portability and Accountability Act (HIPAA) was enacted in 1996.
It establishes national standards for the protection of individually identifiable health
information. HIPAA applies to covered entities including health plans, health care
clearinghouses, and health care providers.

The Privacy Rule protects all individually identifiable health information held or
transmitted by a covered entity, referred to as protected health information (PHI).
PHI includes information about the individual's past, present, or future physical or
mental health condition, the provision of health care, or payment for health care.
""",
    "hipaa_security.txt": """
The HIPAA Security Rule establishes national standards to protect electronic protected
health information (ePHI). The Security Rule requires appropriate administrative,
physical, and technical safeguards to ensure the confidentiality, integrity, and
security of ePHI.

Administrative safeguards include security management processes, assigned security
responsibility, workforce security, and information access management.

Physical safeguards include facility access controls, workstation use policies,
workstation security, and device and media controls.

Technical safeguards include access controls, audit controls, integrity controls,
and transmission security.
""",
    "hipaa_penalties.txt": """
HIPAA violations can result in significant penalties. Civil monetary penalties range
from $100 to $50,000 per violation, with an annual maximum of $1.5 million per
violation category. Criminal penalties can include fines up to $250,000 and
imprisonment for up to 10 years for the most severe offenses.

The Office for Civil Rights (OCR) within the Department of Health and Human Services
(HHS) enforces HIPAA compliance. OCR investigates complaints, conducts compliance
reviews, and provides education and outreach.
""",
}


def main():
    print("=" * 60)
    print("  RAG Pipeline Demo: Full End-to-End")
    print("=" * 60)

    # Create temp directory with sample docs
    with tempfile.TemporaryDirectory() as tmpdir:
        doc_dir = Path(tmpdir) / "documents"
        doc_dir.mkdir()
        for name, content in SAMPLE_DOCS.items():
            (doc_dir / name).write_text(content)

        print(f"\nCreated {len(SAMPLE_DOCS)} sample documents")

        # Initialize components
        config = get_model_config()
        backend = config.get("backend", "ollama")

        if backend == "ollama":
            llm = create_client("ollama", host=config["ollama"]["host"])
            model_name = config["ollama"]["default_model"]
        else:
            llm = create_client("llama_cpp", n_ctx=config["llama_cpp"]["n_ctx"])
            model_name = config["llama_cpp"]["default_model"]

        print(f"Loading LLM: {model_name} ({backend})")
        llm.load_model(model_name)

        embedding = LocalEmbeddingClient(model_name="all-MiniLM-L6-v2")
        embedding.load_model()

        # Use temp dir for ChromaDB too
        chroma_dir = Path(tmpdir) / "chroma"
        store = ChromaVectorStore(persist_directory=str(chroma_dir))

        # Create pipeline
        pipeline = RAGPipeline(
            llm_client=llm,
            embedding_client=embedding,
            vectorstore=store,
        )

        # Ingest documents
        print("\n--- Ingestion ---")
        result = pipeline.ingest(str(doc_dir))
        print(f"Loaded: {result.documents_loaded} documents")
        print(f"Chunks: {result.chunks_created}")
        print(f"Time: {result.time_elapsed:.2f}s")

        # Pipeline stats
        stats = pipeline.get_pipeline_stats()
        print(f"\nPipeline: {stats['document_count']} chunks indexed")

        # Query examples
        queries = [
            "What are the penalties for HIPAA violations?",
            "What technical safeguards does the Security Rule require?",
            "When was HIPAA enacted and what does it protect?",
        ]

        for query in queries:
            print(f"\n{'=' * 50}")
            print(f"Q: {query}")
            print("-" * 50)

            response = pipeline.query(query, max_tokens=256)

            print(f"A: {response.answer}")
            print(f"\nSources: {len(response.sources)} chunks")
            for i, src in enumerate(response.sources[:3]):
                source_file = src.chunk.metadata.get("source", "unknown")
                print(f"  [{i + 1}] {Path(source_file).name} (score: {src.score:.3f})")
            print(f"Latency: {response.latency_ms:.0f}ms")


if __name__ == "__main__":
    main()
