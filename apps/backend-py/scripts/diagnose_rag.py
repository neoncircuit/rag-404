"""
Diagnostic script for RAG retrieval issues.

Run on a specific document to inspect extraction quality, chunking,
retrieval scores, and the generated answer.

Usage:
    python scripts/diagnose_rag.py <path/to/document.pdf>

Exit codes:
    0 - success
    1 - error / no relevant context retrieved
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.ollama_client import OllamaClient
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore


def _assess_extraction_quality(text: str, page_count: int | None, file_type: str) -> str:
    """
    Return a human-readable quality assessment of extracted text.

    Args:
        text: Extracted document text.
        page_count: Number of pages (for PDFs), or None.
        file_type: File extension/type string.

    Returns:
        Quality assessment message.
    """
    if file_type.lower() == "pdf" and page_count:
        chars_per_page = len(text) / max(page_count, 1)
        if not text.strip():
            return (
                "CRITICAL: No text extracted. The PDF may be scanned/image-based and requires OCR. "
                "See docs/setup_guide.md (Optional OCR for scanned PDFs)."
            )
        if chars_per_page < 100:
            return (
                f"WARNING: Very sparse text ({chars_per_page:.0f} chars/page). "
                "PDF may be scanned or have poor text layer. "
                "See docs/setup_guide.md (Optional OCR for scanned PDFs)."
            )
        if chars_per_page < 500:
            return (
                f"CAUTION: Low text density ({chars_per_page:.0f} chars/page). Check extracted text for completeness."
            )
        return f"OK: Good text density ({chars_per_page:.0f} chars/page)."

    if not text.strip():
        return "CRITICAL: Document is empty or could not be read."
    return "OK: Text extracted successfully."


def diagnose_document(
    file_path: str,
    question: str = "who is the defendant in this case",
    min_confidence: float = 0.3,
) -> int:
    """
    Ingest a document and run a RAG query, printing diagnostic information.

    Args:
        file_path: Path to the document to diagnose.
        question: Question to ask after ingestion.
        min_confidence: Minimum retrieval score to include a chunk.

    Returns:
        Exit code (0 if answer was generated, 1 otherwise).
    """
    path = Path(file_path)
    if not path.exists():
        print(f"File not found: {file_path}")
        return 1

    print(f"Diagnosing: {path}")
    print(f"File type: {path.suffix}")

    # Initialize clients
    from config import get_model_config

    config = get_model_config()
    model_name = config.get("ollama", {}).get("default_model", "qwen2.5:7b")
    llm = OllamaClient(host=config.get("ollama", {}).get("host", "http://localhost:11434"))
    llm.load_model(model_name)

    embedding = LocalEmbeddingClient(model_name="all-MiniLM-L6-v2")
    embedding.load_model()

    # Fresh vector store for each run
    store = ChromaVectorStore(
        persist_directory=f"data/embeddings/diagnose_{path.stem}",
        collection_name="test",
    )

    pipeline = RAGPipeline(
        llm_client=llm,
        embedding_client=embedding,
        vectorstore=store,
        chunk_size=512,
        chunk_overlap=50,
        n_results=5,
        chunk_strategy="sentences",
    )

    print("\n--- INGESTING ---")
    result = pipeline.ingest(str(path), original_name=path.name)
    print(f"Documents loaded: {result.documents_loaded}")
    print(f"Chunks created: {result.chunks_created}")
    print(f"Embeddings generated: {result.embeddings_generated}")

    if result.chunks_created == 0:
        print("\nNo chunks were created. The document likely has no extractable text.")
        return 1

    # Load text preview and quality assessment
    print("\n--- EXTRACTION QUALITY ---")
    # Load document text directly via loader to report quality
    from src.rag.ingestion import DocumentLoader

    docs = DocumentLoader().load(str(path))
    total_chars = sum(len(d.content) for d in docs)
    page_count = max(
        (d.metadata.get("page") for d in docs if d.metadata.get("page")),
        default=None,
    )
    file_type = path.suffix.lstrip(".").lower()
    quality = _assess_extraction_quality("\n\n".join(d.content for d in docs), page_count, file_type)
    print(f"Total extracted characters: {total_chars}")
    print(f"Assessment: {quality}")

    # Show sample chunks
    print("\n--- CHUNKS ---")
    chunks = store.get_index_chunks()
    for i, chunk in enumerate(chunks[:5]):
        preview = chunk.content[:400].replace("\n", " ")
        print(f"\nChunk {i}: {preview}...")

    # Query
    print(f"\n--- QUERYING: {question} ---")
    response = pipeline.query(
        question,
        n_results=5,
        min_confidence=min_confidence,
        max_tokens=256,
        temperature=0.2,
        use_citations=True,
    )

    print(f"Sources returned: {len(response.sources)}")
    for i, src in enumerate(response.sources):
        preview = src.chunk.content[:300].replace("\n", " ")
        print(f"\nSource {i + 1} (score={src.score:.3f}):\n{preview}...")

    print(f"\n--- ANSWER ---\n{response.answer}")
    print(f"\nLatency: {response.latency_ms:.1f}ms | Tokens: {response.tokens_used}")

    if not response.sources:
        print("\nNo sources met the confidence threshold. Try lowering min_confidence or check extraction quality.")
        return 1

    return 0


def main() -> int:
    """Parse arguments and run the diagnostic."""
    parser = argparse.ArgumentParser(description="Diagnose RAG retrieval for a document.")
    parser.add_argument("document", help="Path to the document to diagnose")
    parser.add_argument(
        "--question",
        default="who is the defendant in this case",
        help="Question to ask (default: 'who is the defendant in this case')",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.3,
        help="Minimum retrieval score to include a chunk (default: 0.3)",
    )
    args = parser.parse_args()

    return diagnose_document(args.document, question=args.question, min_confidence=args.min_confidence)


if __name__ == "__main__":
    raise SystemExit(main())
