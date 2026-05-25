# Module 4: Building the Retrieval System

## Overview

This module integrates ChromaDB as the vector store and builds the full RAG pipeline orchestrator that ties ingestion, embedding, retrieval, and generation into a single interface.

## ChromaDB

ChromaDB is an open-source vector database that stores embeddings locally. Key features:

- **Persistent storage**: Data survives app restarts (stored in `data/embeddings/chroma/`)
- **Collections**: Organize documents into separate namespaces
- **Metadata filtering**: Filter results by document attributes
- **Cosine similarity**: Default distance metric for semantic search

### Setup

```python
from src.rag.vectorstore import ChromaVectorStore

store = ChromaVectorStore(
    persist_directory="data/embeddings/chroma",
    collection_name="legal_docs",
)
```

### Collections

```python
store.create_collection("medical_records")
store.switch_collection("medical_records")
store.list_collections()  # ["legal_docs", "medical_records"]
store.delete_collection("old_collection")
```

### Adding Documents

```python
store.add_documents(chunks, embeddings)  # chunks and embeddings must match in length
```

### Querying

```python
results = store.query(
    query_embedding=embedding_vector,
    n_results=5,
    where_filter={"file_type": "pdf"},  # Optional metadata filter
)
```

## RAG Pipeline

The `RAGPipeline` class orchestrates the complete flow:

```python
from src.rag.pipeline import RAGPipeline

pipeline = RAGPipeline(
    llm_client=llm,
    embedding_client=embedder,
    vectorstore=store,
)

# Ingest documents
result = pipeline.ingest("path/to/documents/")
print(f"Ingested {result.chunks_created} chunks")

# Query
response = pipeline.query("What does HIPAA require?")
print(response.answer)
for source in response.sources:
    print(f"  Source: {source.chunk.metadata['source']} (score: {source.score:.3f})")
```

### Streaming Queries

```python
for chunk in pipeline.query_stream("Explain HIPAA penalties"):
    print(chunk, end="", flush=True)
```

## Retrieval Strategies

```mermaid
flowchart TD
    Query[Query Embedding] --> Sim[Similarity Search\nTop-N by cosine distance]
    Query --> Thresh[Threshold Filtering\nMin similarity score cutoff]
    Query --> MMR[MMR\nBalances relevance + diversity]

    Sim --> R1[Results ranked by similarity]
    Thresh --> R2[Results above threshold only]
    MMR --> R3[Diverse, relevant results]
```

### Similarity Search (Default)
Returns the N most similar chunks by cosine distance.

### Threshold Filtering
Only returns results above a minimum similarity score.

### MMR (Maximal Marginal Relevance)
Balances relevance with diversity, reducing redundant results.

```python
retriever.retrieve_with_mmr(query, n_results=5, diversity=0.3)
```

## Metadata Filtering

ChromaDB supports filtering by metadata fields:

```python
# Filter by file type
results = store.query(embedding, where_filter={"file_type": "pdf"})

# Filter by source
results = store.query(embedding, where_filter={"source": "contract.pdf"})
```

## Code Reference

- `src/rag/vectorstore.py` - ChromaDB wrapper
- `src/rag/pipeline.py` - Pipeline orchestrator
- `examples/rag_pipeline_demo.py` - Complete working demo

## References

- **ChromaDB** - [Official Docs](https://docs.trychroma.com/) | [GitHub](https://github.com/chroma-core/chroma) | [Cookbook](https://cookbook.chromadb.dev/)
- **HNSW (vector index algorithm)** - Malkov, Y.A. & Yashunin, D.A. (2018). *Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs.* IEEE TPAMI. [arXiv:1603.09320](https://arxiv.org/abs/1603.09320) | [ChromaDB HNSW Config](https://docs.trychroma.com/docs/collections/configure)
- **MMR (Maximal Marginal Relevance)** - Carbonell, J. & Goldstein, J. (1998). *The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries.* ACM SIGIR. [Paper (PDF)](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf)
- **RAG (original paper)** - Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
- **Cosine Similarity** - [Wikipedia](https://en.wikipedia.org/wiki/Cosine_similarity)
