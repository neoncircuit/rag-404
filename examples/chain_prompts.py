"""
Module 3 Demo: RAG Pipeline - From Document to Answer.

End-to-end demo: load a document, chunk, embed, store in ChromaDB, query, and generate.
Run with: python examples/chain_prompts.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_model_config
from src.llm.utils import create_client
from src.llm.embedding_client import LocalEmbeddingClient
from src.rag.ingestion import DocumentLoader
from src.rag.chunker import TextChunker
from src.prompt_engineering.templates import RAGPromptTemplate
from src.prompt_engineering.few_shot import FewShotRAG


# Sample document text for demo (when no file is provided)
SAMPLE_TEXT = """
HIPAA Privacy Rule Overview

The Health Insurance Portability and Accountability Act (HIPAA) Privacy Rule establishes
national standards to protect individuals' medical records and other individually identifiable
health information (collectively defined as "protected health information").

The Privacy Rule applies to health plans, health care clearinghouses, and health care providers
that conduct certain health care transactions electronically. These entities are known as
"covered entities."

Key provisions include:
1. Patients have the right to access their medical records
2. Covered entities must implement safeguards to protect PHI
3. Use and disclosure of PHI is limited to the minimum necessary
4. Patients must be notified of privacy practices
5. Violations can result in civil and criminal penalties

The HIPAA Security Rule specifically addresses electronic PHI (ePHI) and requires
administrative, physical, and technical safeguards. This includes access controls,
audit controls, integrity controls, and transmission security.
"""


def main():
    print("=" * 60)
    print("  RAG Pipeline Demo: Document → Answer")
    print("=" * 60)

    # Check for a user-provided file or use sample
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        loader = DocumentLoader()
        docs = loader.load(file_path)
        text = "\n\n".join(d.content for d in docs)
        print(f"\nLoaded: {file_path} ({len(docs)} documents)")
    else:
        text = SAMPLE_TEXT
        print("\nUsing built-in sample text (HIPAA overview)")
        print("Tip: pass a file path as argument to use your own document")

    # Step 1: Chunk the text
    print("\n--- Step 1: Chunking ---")
    chunker = TextChunker()
    chunks = chunker.chunk_by_sentences(text, chunk_size=300, overlap=1)
    print(f"Created {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        print(f"  Chunk {i}: {len(chunk.content)} chars - '{chunk.content[:60]}...'")

    # Step 2: Embed chunks
    print("\n--- Step 2: Embedding ---")
    embedder = LocalEmbeddingClient(model_name="all-MiniLM-L6-v2")
    embedder.load_model()
    print(f"Embedding model: {embedder.model_name} (dim={embedder.get_embedding_dimension()})")

    start = time.perf_counter()
    embeddings = embedder.embed_documents([c.content for c in chunks])
    embed_time = time.perf_counter() - start
    print(f"Embedded {len(embeddings)} chunks in {embed_time:.2f}s")

    # Step 3: Query embedding
    query = "What are the key provisions of the HIPAA Privacy Rule?"
    print(f"\n--- Step 3: Query ---")
    print(f"Question: {query}")

    query_embedding = embedder.embed_query(query)

    # Step 4: Find most similar chunks (manual similarity for demo)
    import numpy as np
    similarities = []
    for i, emb in enumerate(embeddings):
        sim = np.dot(query_embedding, emb) / (
            np.linalg.norm(query_embedding) * np.linalg.norm(emb)
        )
        similarities.append((i, float(sim)))

    similarities.sort(key=lambda x: x[1], reverse=True)
    top_chunks = similarities[:3]

    print("\nTop matching chunks:")
    for idx, score in top_chunks:
        print(f"  Score {score:.4f}: '{chunks[idx].content[:60]}...'")

    # Step 5: Generate answer
    print(f"\n--- Step 4: Generate ---")
    context = "\n\n".join(chunks[idx].content for idx, _ in top_chunks)

    # Use few-shot template
    few_shot = FewShotRAG()
    prompt = few_shot.format_with_examples(query, context, task_type="qa", n_examples=1)

    config = get_model_config()
    backend = config.get("backend", "ollama")

    if backend == "ollama":
        client = create_client("ollama", host=config["ollama"]["host"])
        model_name = config["ollama"]["default_model"]
    else:
        client = create_client("llama_cpp", n_ctx=config["llama_cpp"]["n_ctx"])
        model_name = config["llama_cpp"]["default_model"]

    print(f"Loading LLM: {model_name} ({backend})")
    client.load_model(model_name)

    start = time.perf_counter()
    answer = client.generate(prompt, max_tokens=256, temperature=0.7)
    gen_time = time.perf_counter() - start

    print(f"\nAnswer:\n{answer}")
    print(f"\nGeneration time: {gen_time:.2f}s")


if __name__ == "__main__":
    main()
