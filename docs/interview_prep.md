# RAG Interview Preparation Guide

> Map of RAG concepts to common interview questions, with every answer grounded in this project's actual implementation. Use this alongside the source code to speak fluently about design decisions.

---

## Interview Architecture Map

```mermaid
mindmap
  root((RAG Interview Topics))
    Architecture
      End-to-end pipeline
      Naive vs Advanced vs Agentic
      RAG vs Fine-tuning
    Data Pipeline
      Chunking strategies
      Chunk size trade-offs
      Embedding model selection
    Retrieval
      Sparse vs Dense vs Hybrid
      MMR and re-ranking
      HNSW indexing
    Generation
      Prompt engineering
      Hallucination prevention
      Citation enforcement
    Evaluation
      Retrieval metrics
      RAGAS framework
      LLM-as-a-judge
    Production
      Latency optimization
      Caching strategies
      Multi-tenancy
```

---

## 1. Architecture Fundamentals

### "What problem does RAG solve that standalone LLMs cannot?"

Three problems:

1. **Static knowledge cutoff** — LLMs know only what they were trained on. RAG injects current, domain-specific documents at query time.
2. **Hallucination** — Without grounding, LLMs fabricate plausible-sounding answers. RAG anchors generation to retrieved evidence.
3. **Domain specificity** — General LLMs lack deep knowledge of private/internal corpora. RAG retrieves from your actual documents.

**In this project**: The entire system exists because lawyers and doctors cannot send documents to cloud APIs. The LLM (Qwen 2.5 7B via Ollama by default, or a local GGUF file via llama.cpp) runs locally, and RAG ensures answers cite specific passages from the ingested documents rather than relying on training knowledge.

### "Walk through an end-to-end RAG pipeline"

This is the most commonly asked question. Expect to whiteboard it.

```mermaid
flowchart LR
    subgraph Ingestion["Ingestion (offline)"]
        A[Document Upload] --> B[Parse: PDF/DOCX/TXT/MD]
        B --> C[Chunk: Sentence/Paragraph/Token]
        C --> D[Embed: all-MiniLM-L6-v2]
        D --> E[(ChromaDB\npersistent store)]
    end

    subgraph Query["Query (runtime)"]
        F[User Question] --> G[Embed query]
        G --> H[Retrieve top-K\nSimilarity/MMR]
        H --> I[Build prompt\ncontext + question]
        I --> J[LLM generates\nstreaming]
        J --> K[Answer + citations]
    end

    E --> H
```

**In this project** — exact code path:

1. **Ingestion**: `POST /api/documents` calls `RAGPipeline.ingest()` which orchestrates `DocumentLoader.load()` → `TextChunker.chunk_by_sentences()` → `LocalEmbeddingClient.embed_documents()` → `ChromaVectorStore.add_documents()`
2. **Query**: `RAGPipeline.query()` calls `LocalEmbeddingClient.embed_query()` → `Retriever.retrieve()` → `RAGPromptTemplate.format_rag_prompt()` → `OllamaClient.generate_stream()` or `LlamaCppClient.generate_stream()`
3. **Streaming**: `RAGPipeline.query_stream()` returns a lazy `AnswerStream` that yields tokens; `POST /api/chat` sends them to the web page as server-sent events

Key file references: `src/rag/pipeline.py:RAGPipeline`, `src/rag/ingestion.py:DocumentLoader`, `src/rag/chunker.py:TextChunker`, `src/rag/retriever.py:Retriever`

### "Compare RAG vs Fine-tuning vs both"

| Dimension | RAG | Fine-tuning | Both |
|-----------|-----|-------------|------|
| Knowledge updates | Instant (swap documents) | Requires retraining | Instant + behavioral |
| Cost | Retrieval + inference | Training compute | Highest |
| Hallucination risk | Lower (grounded) | Still present | Lowest |
| Best for | Changing knowledge, citations | Style/format/task adaptation | Premium production systems |
| This project | Required — documents change per case | Not applicable — offline constraint | Future: fine-tune embedding model on domain data |

**Decision justification**: RAG was chosen because legal/medical documents change per case. Fine-tuning would bake in knowledge from one set of documents, making the system brittle when new cases arrive. The project's `model_config.yaml` supports swapping models, but the retrieval-augmented approach keeps knowledge external and auditable.

### "Explain Naive RAG vs Advanced RAG vs Agentic RAG"

```mermaid
flowchart TD
    subgraph Naive["Naive RAG"]
        N1[Query] --> N2[Retrieve top-K]
        N2 --> N3[Generate]
    end

    subgraph Advanced["Advanced RAG"]
        A1[Query] --> A2[Query rewrite / HyDE]
        A2 --> A3[Hybrid retrieve\nDense + Sparse]
        A3 --> A4[Re-rank with cross-encoder]
        A4 --> A5[Generate with citations]
    end

    subgraph Agentic["Agentic RAG"]
        B1[Query] --> B2[Agent decides:\nretrieve? decompose?]
        B2 --> B3[Iterative retrieval\nquery refinement]
        B3 --> B4[Sufficient?]
        B4 -->|No| B2
        B4 -->|Yes| B5[Generate + verify]
    end
```

**In this project**: The system sits between Naive and Advanced. It implements:
- Multiple retrieval strategies (similarity, threshold, MMR) — `src/rag/retriever.py`
- Recursive and semantic chunking, alongside character/sentence/paragraph/token strategies — `src/rag/chunker.py`
- Hybrid search (BM25 + dense, fused with RRF) — `src/rag/bm25_retriever.py`, off by default
- Cross-encoder re-ranking — `src/rag/reranker.py`, off by default
- HyDE and conversational query rewriting — `src/rag/hyde.py`, `src/rag/query_rewriter.py` (HyDE off by default)
- Domain-specific prompt templates (legal, medical) — `config/prompt_templates.yaml`
- Few-shot examples per domain — `src/prompt_engineering/few_shot.py`
- Map-reduce summarization for full-document queries — `src/rag/pipeline.py`
- Four-layer injection defense — `src/rag/content_validator.py`, `retrieval_filter.py`, `context_assembler.py`, `output_validator.py`

Advanced features are config-driven and default off, so the pipeline can be measured with and without them. Not yet in the pipeline: agentic iterative retrieval — `RAGChain` in `src/prompt_engineering/chainer.py` prototypes it but is not wired into `RAGPipeline`.

---

## 2. Chunking Strategies

### "What is chunking and why does chunk size matter?"

Large documents cannot be embedded as single vectors — the embedding would average away all meaning, and the LLM context window is finite. Chunking splits documents into passages that are:
- Small enough for meaningful embeddings
- Large enough to preserve context
- Overlapping to prevent losing information at boundaries

**Size trade-off table:**

| Chunk Size | Precision | Context | Best For |
|------------|-----------|---------|----------|
| 128-256 tokens | High (specific) | Low (may miss broader point) | Factoid QA, definitions |
| 512 tokens | Balanced | Balanced | General purpose (recommended default) |
| 1024+ tokens | Low (vague embedding) | High (more surrounding text) | Summarization, narrative |

**In this project**: `TextChunker` in `src/rag/chunker.py` implements four strategies with defaults tuned to 512-character chunks and 50-character overlap (10%).

### "Compare chunking strategies"

**In this project** — all four are implemented:

| Strategy | How it works | Pros | Cons | Code |
|----------|-------------|------|------|------|
| Character-based | Fixed window with overlap | Fast, simple | May split mid-sentence | `chunk_by_characters()` |
| Sentence-based | Splits on sentence boundaries, overlap in sentences | Respects linguistics | Sentence tokenizer dependency | `chunk_by_sentences()` |
| Paragraph-based | Splits on paragraph breaks, merges small ones | Preserves document structure | Fails on poorly formatted text | `chunk_by_paragraphs()` |
| Token-based | Uses model tokenizer for exact token counts | Precise context window control | Requires loaded model | `chunk_by_tokens()` |

**Interview answer**: "I chose sentence-based as the default because legal and medical documents have well-formed sentence boundaries. Character-based is too blunt — it splits mid-sentence, which degrades embedding quality for domain-specific text. Token-based is ideal but requires a loaded model, so it's available as an option for precision use cases."

### "How do you choose optimal chunk size and overlap?"

Start with 512 tokens / 10% overlap, then iterate:
1. Run retrieval evaluation (Precision@K, Recall@K) on a labeled test set
2. Check if retrieved chunks contain the information needed to answer
3. If too many chunks are needed → increase chunk size
4. If embeddings are too vague → decrease chunk size
5. If boundary information is lost → increase overlap

**In this project**: Defaults come from `config/prompt_templates.yaml` under `chunking` settings. The `chunk_size=512` and `overlap=50` are configurable without code changes.

---

## 3. Embedding Models

### "What is a vector embedding?"

A fixed-length numerical representation of text that captures semantic meaning. Semantically similar text produces similar vectors (high cosine similarity). This enables searching by meaning rather than by keyword match.

**In this project**: `LocalEmbeddingClient` in `src/llm/embedding_client.py` wraps Sentence Transformers, specifically `all-MiniLM-L6-v2`:
- 384-dimensional vectors
- L2 normalization applied
- Batch processing (32 documents at a time)
- Cached in SQLite via `EmbeddingCache` to avoid recomputation

### "How do you choose an embedding model?"

| Factor | Consideration |
|--------|--------------|
| Dimension | Higher = more expressive but more memory/compute |
| Domain | General vs domain-fine-tuned |
| Speed | Latency per embedding |
| Size | Model file size, memory usage |
| Language | Multilingual support |

**In this project**: `all-MiniLM-L6-v2` was chosen because:
- Small (80MB) — fits on consumer hardware
- Fast — optimized for sentence-level embeddings
- Good quality for English text
- No cloud dependency — downloads once from HuggingFace, then cached locally
- The `model_config.yaml` makes it swappable for domain-specific models

### "How would you evaluate embedding model quality?"

Run a retrieval benchmark:
1. Create a labeled dataset: 50+ (query, relevant_chunk_ids) pairs from your domain
2. Embed all chunks, run queries, measure Recall@K and MRR
3. Compare models on recall, latency, and memory

**In this project**: `docs/evaluation.md` describes the implemented evaluation framework. `src/eval/retrieval_metrics.py` implements Precision@K, Recall@K, and MRR as pure Python functions; `src/rag/evaluator.py` combines them with LLM-as-a-judge scoring and logs results to MLflow. `scripts/run_eval.py` runs the comparison between basic and full feature configurations.

---

## 4. Retrieval Methods

### "Compare sparse (BM25), dense (vector), and hybrid retrieval"

| Method | How it works | Best for | Weakness |
|--------|-------------|----------|----------|
| Sparse (BM25) | Keyword frequency matching | Exact terms, IDs, codes | Misses synonyms, semantics |
| Dense (vector) | Embedding similarity | Semantic matching, paraphrases | Misses exact rare terms |
| Hybrid | Combines both via RRF or learned merge | Production systems | Higher complexity, latency |

**When BM25 outperforms dense**: Error codes, product SKUs, proper nouns, statute numbers — anything where the exact string matters more than the meaning.

**In this project**: Dense retrieval through ChromaDB cosine similarity is the default, with hybrid BM25 + dense search available behind `advanced_rag.hybrid_search.enabled` (off by default). The `Retriever` class in `src/rag/retriever.py` supports three dense modes:

```mermaid
flowchart TD
    Q[Query Embedding] --> S[Similarity Search\ntop-N by cosine]
    Q --> T[Threshold Filter\nmin similarity cutoff]
    Q --> M[MMR\nrelevance + diversity]

    S --> R1[Ranked by score]
    T --> R2[Above threshold only]
    M --> R3[Diverse, non-redundant]
```

### "What is MMR (Maximal Marginal Relevance)?"

MMR prevents the retriever from returning near-duplicate chunks. It balances:
- **Relevance**: similarity to the query
- **Diversity**: dissimilarity to already-selected results

Formula: `MMR = lambda * sim(chunk, query) - (1-lambda) * max(sim(chunk, selected))`

**In this project**: `Retriever.retrieve_with_mmr(query, n_results=5, diversity=0.3)` in `src/rag/retriever.py`. The `diversity` parameter is lambda — 0.3 means 70% weight on relevance, 30% on diversity.

### "What is re-ranking and when would you skip it?"

Re-ranking uses a cross-encoder (reads query + chunk together) for higher-quality scoring than bi-encoder similarity. Adds 100-300ms latency.

Skip re-ranking when:
- Latency budget is tight (<200ms total)
- Corpus is small (<10K chunks)
- Initial retrieval quality is already sufficient (high Recall@K)

**In this project**: Implemented in `src/rag/reranker.py` as `CrossEncoderReranker`, using `cross-encoder/ms-marco-MiniLM-L-6-v2` over the top 20 candidates. It is disabled by default (`advanced_rag.reranker.enabled: false`) because in the legal baseline (`docs/lessons.md`) all features together were not more correct than the basic setup and took about twice as long. Until 2026-12-25 the re-ranker only got the final 5 chunks; choosing from 20 fixed three wrong answers ("Re-ranking needs candidates" in `docs/lessons.md`). Re-ranking has not been measured on its own yet.

### "What is HyDE (Hypothetical Document Embeddings)?"

Generate a hypothetical answer to the query, embed that answer, and use it for retrieval instead of the query embedding. Bridges the gap between short queries and long document chunks.

**In this project**: Implemented in `src/rag/hyde.py` as `HyDETransformer`, config-driven and off by default. It generates a hypothetical answer with the local LLM, embeds it for dense retrieval, while BM25 keeps using the original query text so keyword precision is not lost.

---

## 5. Vector Databases & Indexing

### "Compare vector database options"

| Database | Type | Best for | Scale |
|----------|------|----------|-------|
| Faiss | Library | Fast local search, research | Millions |
| ChromaDB | Embedded DB | Prototyping, small-medium apps | <1M |
| Qdrant | Standalone server | Production self-hosted | 100M+ |
| Milvus | Distributed | Enterprise, billion-scale | Billion+ |
| Pinecone | Managed service | Zero-ops SaaS | 100M+ |
| pgvector | Postgres extension | Simplest for existing DBs | <10M |

**In this project**: ChromaDB was chosen because:
- Embedded (no separate server) — fits the fully offline constraint
- Persistent storage in `data/embeddings/chroma/`
- Zero network calls at runtime
- Sufficient for single-user professional use (thousands of documents, not millions)

### "Explain HNSW indexing"

Hierarchical Navigable Small World — a graph-based approximate nearest neighbor algorithm:

```mermaid
flowchart TD
    subgraph Top["Top Layer (sparse)"]
        T1[Node] --- T2[Node]
    end

    subgraph Mid["Middle Layer"]
        M1[Node] --- M2[Node] --- M3[Node] --- M4[Node]
    end

    subgraph Bot["Bottom Layer (dense)"]
        B1[Node] --- B2[Node] --- B3[Node] --- B4[Node] --- B5[Node] --- B6[Node]
    end

    T1 --> M1
    T2 --> M3
    M1 --> B1
    M2 --> B3
    M3 --> B4
    M4 --> B6
```

- **Top layers**: Sparse, long-range hops for fast navigation
- **Bottom layers**: Dense, fine-grained neighbors for precision
- **Search**: Start at top, greedily descend to nearest neighbor at each layer

Key parameters:
- `M`: Max connections per node (higher = better recall, more memory)
- `ef_construction`: Build-time search width (higher = better graph quality)
- `ef_search`: Query-time search width (higher = better recall, slower)

**In this project**: ChromaDB uses HNSW internally. The `ChromaVectorStore` in `src/rag/vectorstore.py` configures cosine similarity space. HNSW parameters are ChromaDB defaults, tunable via collection metadata.

---

## 6. Prompt Engineering & Generation

### "How do you engineer prompts for RAG?"

```mermaid
flowchart LR
    A[System Prompt\nSets persona + domain] --> B[Context\nRetrieved chunks\nwith citations]
    B --> C[Few-shot examples\nDomain-specific QA pairs]
    C --> D[User Question]
    D --> E[Instructions\nCite sources, say if unsure]
```

**In this project**: Three layers of prompt engineering:

1. **System prompts** (`config/prompt_templates.yaml`): Default, legal, and medical personas. The legal prompt instructs the model to identify holdings, cite statutes, and note jurisdiction.

2. **RAG template** (`src/prompt_engineering/templates.py`): `RAGPromptTemplate.format_rag_prompt()` inserts retrieved context and the query into a structured template with citation instructions.

3. **Few-shot examples** (`src/prompt_engineering/few_shot.py`): `FewShotRAG.format_with_examples()` prepends domain-specific example QA pairs to guide the model's output format.

### "How do you prevent hallucinations in RAG?"

Defense-in-depth strategy:

| Layer | Technique | Implementation |
|-------|-----------|----------------|
| Retrieval | High recall — get the right chunks | MMR + threshold filtering (min_confidence=0.3) |
| Prompt | Explicit citation instructions | "Cite the source chunk number for each claim" |
| Generation | Low temperature | `temperature=0.2` in model config |
| Post-generation | Citation verification | Check that cited chunk IDs exist in retrieved set |
| Fallback | Abstention | If no chunks meet threshold, return "I don't have enough information" |

**In this project**: The pipeline in `src/rag/pipeline.py` implements fallback: if no chunks exceed `min_confidence`, it returns a message saying insufficient information was found, rather than forcing an answer. The `Retriever` also supports `retrieve_with_threshold()` to enforce quality gates.

### "What is the 'lost in the middle' problem?"

LLMs pay more attention to the beginning and end of the context window, ignoring middle content. Research shows this affects all major models.

Solutions:
- **Re-order retrieved chunks**: Place the most relevant at start and end
- **Map-reduce**: Process chunks in batches rather than stuffing all into one prompt
- **Refine chain**: Iteratively build an answer, one chunk at a time

**In this project**: Map-reduce summarization in `src/rag/pipeline.py` processes chunks in batches of 10, summarizes each batch independently, then combines the partial summaries. This avoids stuffing hundreds of chunks into a single prompt where middle content would be ignored. Capped at `max_batches=20` to prevent context overflow.

---

## 7. Evaluation Metrics

### "How do you evaluate a RAG system?"

Layer evaluation by pipeline stage:

```mermaid
flowchart TD
    subgraph Retrieval["Retrieval Quality"]
        R1[Precision@K]
        R2[Recall@K]
        R3[MRR]
        R4[NDCG]
    end

    subgraph Generation["Generation Quality"]
        G1[Faithfulness\nNo hallucination]
        G2[Relevance\nAnswers the question]
        G3[Completeness\nCovers key points]
        G4[Correctness\nAgrees with checked notes]
    end

    subgraph Production["Production Metrics"]
        P1[Latency p50/p95/p99]
        P2[Cost per query]
        P3[User satisfaction]
    end
```

**In this project**: `docs/evaluation.md` documents the implemented framework:

- **Retrieval**: Precision@K, Recall@K, MRR — pure Python functions in `src/eval/retrieval_metrics.py`, no external dependencies
- **Generation**: Faithfulness (every claim grounded in context), Relevance (answers the question), Completeness (covers all key points), Correctness (agrees with notes a human checked)
- **Judge**: the local Ollama judge (`qwen2.5:7b` by default) scores each criterion 1-5 via the prompts in `config/prompt_templates.yaml`; Gemini and Anthropic judges are opt-in for evaluation only
- **Orchestration**: `RAGEvaluator` in `src/rag/evaluator.py` combines metrics and judge scores and logs per-sample and aggregate metrics to MLflow

### "Explain the RAGAS framework"

RAGAS (Retrieval Augmented Generation Assessment) is the academic standard for automated RAG evaluation. Four core metrics:

| Metric | Measures | Requires |
|--------|----------|----------|
| Faithfulness | Claims grounded in context? | Generated answer + retrieved context |
| Answer Relevance | Answer addresses the query? | Generated answer + query |
| Context Precision | Are relevant chunks ranked high? | Retrieved context + ground truth |
| Context Recall | Were all relevant chunks found? | Retrieved context + ground truth |

**Why this project doesn't use RAGAS directly**: RAGAS typically requires OpenAI API calls for evaluation, which violates the offline constraint. Instead, the project uses LLM-as-a-judge, and generation and judging are separate choices. The default judge is the local Ollama backend (`qwen2.5:7b`), which keeps a default run fully offline; Gemini 2.5 Flash and Anthropic are opt-in judges for evaluation only. Qwen 2.5 7B was chosen over Mistral 7B as the default **generation** model after the legal-domain evaluation in `docs/lessons.md`, where Gemini 2.5 Flash scored the comparison so Qwen did not judge its own answers (the medical run in the same document used the local Ollama judge). Trade-off: slightly less calibrated scoring than RAGAS, but zero network dependency by default.

### "How do you detect whether a bad answer came from poor retrieval or poor generation?"

Diagnostic approach:
1. **Check retrieval first**: Was the correct chunk in the top-K results? If not → retrieval problem (embedding model, chunk size, or query formulation)
2. **If retrieval was correct**: The right context was available but the model produced a bad answer → generation problem (prompt quality, model capability, temperature)
3. **Ablation testing**: Swap the retriever or generator independently to isolate the bottleneck

**Interview answer**: "I'd check Recall@K against a labeled test set. If the relevant chunks are in the top results but the answer is wrong, the bottleneck is generation — maybe the prompt needs better instructions or the model lacks domain capability. If the relevant chunks aren't retrieved, the bottleneck is retrieval — maybe the embedding model doesn't capture domain semantics, or chunk size is wrong."

### "What is LLM-as-a-judge?"

Use a (typically stronger) LLM to evaluate another LLM's outputs. The judge receives the generated answer and source context, then scores on specific criteria with a structured rubric.

**In this project**: The judge prompts live in `config/prompt_templates.yaml` (`judge_faithfulness`, `judge_relevance`, `judge_completeness_notes`, `judge_correctness`) and use a 1-5 scale for each criterion. Faithfulness, for example:

```
Score (1-5):
1 = Most claims are unsupported
2 = Several claims are unsupported
3 = Some claims unsupported, most supported
4 = Nearly all claims supported, minor gaps
5 = Every claim is directly supported by the context
```

**Why correctness is separate from faithfulness**: a judge that sees only the retrieved text gives "the documents do not say" a top score even when retrieval missed the passage. Comparing with notes a human checked shows that failure, and the pair tells where to look: faithful but wrong points to retrieval, unfaithful points to generation.

Limitations acknowledged: the judge model has its own biases. For legal/medical domains, human review remains the gold standard. LLM-as-a-judge is a scalable first-pass filter.

---

## 8. Production Considerations

### "What are the latency bottlenecks in RAG?"

```mermaid
flowchart LR
    A[User Query] --> B[Embed Query\n50-200ms]
    B --> C[Vector Search\n5-50ms]
    C --> D[LLM Generation\n500-5000ms]
    D --> E[Total: 0.5-5s]

    style D fill:#f66,stroke:#a33,color:#fff
```

The LLM generation step dominates. Mitigations:

| Bottleneck | Mitigation | In this project |
|------------|-----------|-----------------|
| Embedding generation | Cache embeddings in SQLite | `EmbeddingCache` — SHA256-keyed, avoids recomputation |
| LLM generation | Stream tokens to UI | `AnswerStream` + `stream_to_chat()` |
| Repeated queries | Cache full responses | `ResponseCache` — keyed by prompt + model + temperature |
| Large context | Limit chunks, use map-reduce | `max_batches=20` cap, `max_char` truncation in retriever |
| Model loading | Keep model warm in memory | Ollama keeps models loaded; llama.cpp loads on first call |

### "How do you handle caching?"

**In this project** — two-layer SQLite caching (`src/utils/cache.py`):

1. **EmbeddingCache**: Key = SHA256(text + model_name). Avoids re-embedding the same chunk or query. Critical for repeated queries and re-ingestion of unchanged documents.

2. **ResponseCache**: Key = SHA256(prompt + model_name + temperature). Caches full LLM responses. Useful during development and for identical queries.

Both use SQLite — zero extra infrastructure, persistent across restarts, stored in `data/cache/`.

### "How do you design RAG for frequently changing data?"

| Approach | When to use |
|----------|-------------|
| Incremental re-indexing | Add/delete individual documents without full rebuild |
| TTL-based invalidation | Time-sensitive data (news, regulations) |
| Versioned indexes | Blue-green deployment, zero-downtime reindex |
| Cache invalidation | Invalidate embedding + response caches for changed docs |

**In this project**: `ChromaVectorStore.delete_by_document_id()` supports incremental updates — delete a document's chunks and re-ingest without touching other documents. The embedding cache avoids recomputation for unchanged chunks.

### "What are common RAG failure modes?"

| Failure Mode | Cause | Detection | Fix |
|-------------|-------|-----------|-----|
| Retrieval miss | Query doesn't match any chunk semantically | Low top-K scores | Better embeddings, hybrid search, query expansion |
| Context poisoning | Irrelevant chunks dilute the signal | High noise in retrieved chunks | Threshold filtering, re-ranking |
| Hallucination despite grounding | LLM ignores context and fabricates | Citation check fails | Lower temperature, explicit citation instructions |
| Stale data | Documents changed but index not updated | Answer contradicts current docs | Incremental re-indexing |
| Embedding drift | Model updated, old embeddings incompatible | Score drops after model swap | Full re-embedding |
| Prompt injection via documents | Malicious text in uploaded docs manipulates LLM | Unexpected behavior | Input sanitization, output guardrails |

---

## 9. Agentic RAG (Emerging 2026 Topic)

### "How does Agentic RAG differ from classical RAG?"

```mermaid
flowchart TD
    subgraph Classical["Classical RAG"]
        C1[Query] --> C2[Retrieve]
        C2 --> C3[Generate]
    end

    subgraph Agentic["Agentic RAG"]
        A1[Query] --> A2[Agent: decompose query?]
        A2 --> A3[Retrieve subset 1]
        A3 --> A4[Sufficient?]
        A4 -->|No| A5[Refine query]
        A5 --> A3
        A4 -->|Yes| A6[Retrieve subset 2]
        A6 --> A7[Synthesize + verify]
    end
```

Key differences:
- **Autonomy**: Agent decides when to retrieve, what to search, whether to iterate
- **Tool use**: Agent can call calculators, APIs, databases — not just vector search
- **Iteration**: Multiple retrieve-generate cycles until the answer is satisfactory
- **Cost**: Higher latency and compute, but higher quality on complex queries

**In this project**: `src/prompt_engineering/chainer.py` implements `RAGChain` with three chain types:
- `retrieve_and_generate` — classical single-pass
- `iterative_retrieval` — multi-round query refinement (proto-agentic)
- `summarize_then_answer` — two-step for long contexts

### "Compare agentic patterns: ReAct, Plan-and-Execute, Multi-Agent"

| Pattern | How it works | Best for |
|---------|-------------|----------|
| ReAct | Interleave reasoning (Thought) + tool calls (Action) per step | 1-5 step tasks, debugging |
| Plan-and-Execute | Decompose into DAG of subtasks, execute in order | Complex multi-step workflows |
| Multi-Agent | Specialized agents collaborate, each with own tools | Large systems, domain expertise |

**Interview framing**: "Our system uses a chain-based approach — the `RAGChain` in `chainer.py` supports iterative retrieval, which is a lightweight form of ReAct. A full agent would add tool use (web search, calculator), autonomous planning, and a feedback loop. The trade-off is complexity and latency."

---

## 10. System Design Interview Framework

### "Design a RAG system for [domain]"

Use this framework to structure your answer:

```
1. Requirements (2 min)
   - Functional: what queries? what documents? what output?
   - Non-functional: latency, throughput, scale, privacy/compliance

2. High-level architecture (3 min)
   - Draw the ingestion + query pipeline
   - Identify key components: parser, chunker, embedder, vector DB, LLM, cache

3. Deep dive on 1-2 components (5 min)
   - Chunking strategy + why
   - Retrieval method + why
   - Evaluation approach

4. Trade-offs and alternatives (3 min)
   - "I chose X over Y because..."
   - "If we needed to scale to Z, I'd change..."

5. Production concerns (2 min)
   - Monitoring, caching, incremental updates, safety
```

### Sample answer: "Design a RAG system for legal document search"

**Requirements**: Lawyers query case files, statutes, and contracts. Must cite sources. Fully private (no cloud). Latency < 3s. Thousands of documents per case.

**Architecture**: Ingestion pipeline parses PDFs (pypdf), chunks by sentences (respects legal paragraph structure), embeds with domain-specific sentence-transformer, stores in ChromaDB. Query pipeline embeds question, retrieves top-10 with MMR, formats prompt with citation instructions, generates with local Qwen 2.5 7B.

**Why these choices**:
- Sentence chunking over character-based: legal text has well-formed sentences, character splitting breaks clauses
- MMR over pure similarity: legal documents have repetitive boilerplate, MMR prevents returning 5 near-identical jurisdiction paragraphs
- Local LLM over API: attorney-client privilege prohibits cloud transmission
- ChromaDB over Pinecone: embedded, no network, sufficient for case-level scale

**If scaling**: Switch ChromaDB to Qdrant for multi-user concurrent access. Add BM25 hybrid search for statute number lookups. Add re-ranking with cross-encoder for precision.

---

## Quick-Reference: Design Patterns in This Project

| Pattern | Where | Why |
|---------|-------|-----|
| Strategy | `LocalLLMBase` → `OllamaClient` / `LlamaCppClient` | Swap LLM backends without changing pipeline code |
| Factory | `create_client()` in `src/llm/utils.py` | Single point of backend instantiation, config-driven |
| Repository | `ChromaVectorStore` | Abstracts database operations from pipeline logic |
| Template Method | `RAGPipeline` fixed flow, pluggable components | Pipeline steps are stable, strategies are configurable |
| DTO | `Chunk`, `Document`, `RetrievalResult`, `RAGResponse` | Clean data passing between layers |
| Cache-aside | `EmbeddingCache`, `ResponseCache` | Check cache first, compute on miss, store result |

---

## Key Architectural Decision Justifications

These are the "why did you..." questions interviewers love:

| Decision | Justification |
|----------|---------------|
| No LangChain/LlamaIndex | Educational value, minimal dependencies, full control over every component. Demonstrates understanding of what frameworks abstract away. |
| No cloud APIs | Confidentiality constraint. Privileged legal files and medical records should not leave the machine. |
| Dual backend (Ollama + llama.cpp) | Ollama for easy setup and model management; llama.cpp for direct GGUF loading with fine-grained GPU control. Strategy pattern makes them interchangeable. |
| ChromaDB over Faiss | Persistent storage out-of-the-box, metadata filtering, collections. Faiss is faster for pure ANN but requires building persistence yourself. |
| Sentence Transformers over OpenAI embeddings | Runs locally, no API key, 80MB model, sufficient quality for English text. |
| SQLite for caching | Zero infrastructure, already available, persistent. Avoids adding Redis or Memcached. |
| Config-driven (YAML) | Non-programmers can adjust behavior. Separates configuration from code. Makes the system tunable without deployments. |
| Map-reduce summarization | Standard RAG retrieval fails for "summarize this document" — semantic search returns chunks similar to the word "summarize", not the most important content. Map-reduce processes ALL chunks. |

---

## References

- **RAG (original paper)** - Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS 2020. [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
- **RAGAS** - Es, S. et al. (2024). *RAGAS: Automated Evaluation of Retrieval Augmented Generation.* [arXiv:2309.15217](https://arxiv.org/abs/2309.15217)
- **LLM-as-a-Judge** - Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS 2023. [arXiv:2306.05685](https://arxiv.org/abs/2306.05685)
- **HNSW** - Malkov, Y.A. & Yashunin, D.A. (2018). *Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs.* IEEE TPAMI. [arXiv:1603.09320](https://arxiv.org/abs/1603.09320)
- **MMR** - Carbonell, J. & Goldstein, J. (1998). *The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries.* ACM SIGIR.
- **Lost in the Middle** - Liu, N.F. et al. (2023). *Lost in the Middle: How Language Models Use Long Contexts.* [arXiv:2307.03172](https://arxiv.org/abs/2307.03172)
- **HyDE** - Gao, L. et al. (2022). *Precise Zero-Shot Dense Retrieval without Relevance Labels.* [arXiv:2212.10496](https://arxiv.org/abs/2212.10496)
- **ReAct** - Yao, S. et al. (2022). *ReAct: Synergizing Reasoning and Acting in Language Models.* ICLR 2023. [arXiv:2210.03629](https://arxiv.org/abs/2210.03629)
- **Sentence Transformers** - Reimers, N. & Gurevych, I. (2019). *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.* EMNLP 2019. [arXiv:1908.10084](https://arxiv.org/abs/1908.10084)
- **Faithfulness in RAG** - Shuster, K. et al. (2021). *Retrieval Augmentation Reduces Hallucination in Conversation.* EMNLP 2021. [arXiv:2104.07567](https://arxiv.org/abs/2104.07567)
