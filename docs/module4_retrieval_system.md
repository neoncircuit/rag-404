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
response = pipeline.query("What safeguards does the Security Rule require?")
print(response.answer)
for source in response.sources:
    print(f"  Source: {source.chunk.metadata['source']} (score: {source.score:.3f})")

# Summarize an ingested document (map-reduce over chunks)
for chunk in pipeline.summarize_document():
    print(chunk, end="", flush=True)
```

### Streaming Queries

```python
for chunk in pipeline.query_stream("Explain civil penalty ranges for violations"):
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

## Advanced Retrieval (Config-Gated)

Hybrid search (BM25 + dense + **RRF**), **HyDE**, and **cross-encoder re-ranking** are implemented and wired into `RAGPipeline`, but they stay **off by default** in `config/model_config.yaml` under `advanced_rag`.

```mermaid
flowchart LR
    Q[User query] --> Rewrite[Optional query rewrite]
    Rewrite --> HyDE[Optional HyDE]
    HyDE --> Dense[Dense retrieve]
    Rewrite --> BM25[BM25 sparse]
    Dense --> RRF[RRF fusion]
    BM25 --> RRF
    RRF --> Rerank[Optional cross-encoder]
    Rerank --> Gen[Generate with citations]
```

### Enable in config

```yaml
advanced_rag:
  hybrid_search:
    enabled: true
    rrf_k: 60
    dense_weight: 0.5
    sparse_weight: 0.5
  hyde:
    enabled: true
  reranker:
    enabled: true
    model: "cross-encoder/ms-marco-MiniLM-L-6-v2"
```

### Override per query

```python
response = pipeline.query(
    "What dosage is recommended?",
    use_hybrid=True,
    use_hyde=False,
    use_reranking=False,
)
```

### When to use (and when not to)

| Feature | Helps | Can hurt |
|---------|-------|----------|
| **RRF hybrid** | Exact terms (case numbers, drug names) + semantics | Noise if sparse hits are irrelevant |
| **HyDE** | Vague / underspecified questions | Factoid lookups where the raw query already matches |
| **Cross-encoder re-rank** | Precision on clean corpora | Only reorders the chunks already kept; cannot recover a passage that retrieval missed |

In the [legal baseline](lessons.md#legal-baseline-judged-with-notes-2026-12-24), **all features together** (recursive chunks, hybrid, HyDE and reranking) were not more correct than the basic dense pipeline on one legal article, found fewer of the right pages for analytical questions and took about twice as long. The runs do not show which feature is responsible. Measure with `scripts/run_eval.py --domain legal --configs basic,full` before making “full features” a default.

### Code reference

- `src/rag/bm25_retriever.py` — BM25 + `fuse_rrf`
- `src/rag/hyde.py` — hypothetical document embeddings
- `src/rag/reranker.py` — cross-encoder re-scoring
- `src/rag/pipeline.py` — orchestration and per-call overrides

## Metadata Filtering

ChromaDB supports filtering by metadata fields:

```python
# Filter by file type
results = store.query(embedding, where_filter={"file_type": "pdf"})

# Filter by source
results = store.query(embedding, where_filter={"source": "contract.pdf"})
```

## Code Reference

- `src/rag/vectorstore.py` - ChromaDB wrapper (anonymous telemetry disabled)
- `src/rag/pipeline.py` - Pipeline orchestrator (query, stream, summarize)
- `src/rag/bm25_retriever.py` / `hyde.py` / `reranker.py` - Advanced retrieval
- `examples/rag_pipeline_demo.py` - Complete working demo

## References

- **ChromaDB** - [Official Docs](https://docs.trychroma.com/) | [Telemetry](https://docs.trychroma.com/docs/overview/telemetry) | [GitHub](https://github.com/chroma-core/chroma)
- **HNSW (vector index algorithm)** - Malkov, Y.A. & Yashunin, D.A. (2018). *Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs.* IEEE TPAMI. [arXiv:1603.09320](https://arxiv.org/abs/1603.09320) | [ChromaDB HNSW Config](https://docs.trychroma.com/docs/collections/configure)
- **RRF (Reciprocal Rank Fusion)** - Cormack, G.V., Clarke, C.L.A. & Buettcher, S. (2009). *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods.* SIGIR. [ACM](https://dl.acm.org/doi/10.1145/1571941.1572114)
- **HyDE** - Gao, L. et al. (2022). *Precise Zero-Shot Dense Retrieval without Relevance Labels.* [arXiv:2212.10496](https://arxiv.org/abs/2212.10496)
- **MMR (Maximal Marginal Relevance)** - Carbonell, J. & Goldstein, J. (1998). *The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries.* ACM SIGIR. [Paper (PDF)](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf)
- **RAG (original paper)** - Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
- **Cosine Similarity** - [Wikipedia](https://en.wikipedia.org/wiki/Cosine_similarity)
