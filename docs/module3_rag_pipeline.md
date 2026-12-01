# Module 3: RAG Pipeline Basics

## Overview

RAG (Retrieval-Augmented Generation) combines search with language models. Instead of relying solely on the LLM's training knowledge, RAG retrieves relevant documents and provides them as context, producing more accurate, source-grounded answers.

## Pipeline Architecture

```mermaid
flowchart LR
    subgraph Ingest["Ingestion Phase"]
        A[Document] --> B[Ingestion]
        B --> C[Chunking]
        C --> D[Embedding]
        D --> E[(Storage)]
    end

    subgraph Query["Query Phase"]
        F[Query] --> G[Embedding]
        G --> H[Retrieval]
        E --> H
        H --> I[Context Formatting]
        I --> J[LLM]
        J --> K[Answer]
    end
```

## Document Ingestion

The `DocumentLoader` class handles multiple file formats:

| Format | Library | Features |
|--------|---------|----------|
| PDF | pypdf (default) | Per-page extraction, metadata, quality warnings |
| PDF (optional) | ocrmypdf + Tesseract | Config-gated OCR fallback for scans |
| DOCX | python-docx | Paragraph-level extraction |
| TXT | Built-in | UTF-8/Latin-1 auto-detection |
| Markdown | Built-in | Section-aware loading |

```python
from src.rag.ingestion import DocumentLoader

loader = DocumentLoader()
docs = loader.load("legal_brief.pdf")      # PDF
docs = loader.load_directory("documents/")  # Batch loading
```

```mermaid
flowchart TD
    A[PDF] --> B[pypdf extract]
    B --> C{Quality assess}
    C -->|ok| D[Documents with source/page]
    C -->|trigger match + OCR on| E[Optional Tesseract path]
    E --> F[Searchable PDF]
    F --> D
    C -->|OCR off / no match| G[Warn + keep pypdf text]
    G --> D
```

Default PDF extraction stays **pypdf-only**. Optional OCR is disabled unless `ingestion.ocr.enabled: true` in `config/model_config.yaml`. See [Optional OCR for scanned PDFs](setup_guide.md#optional-ocr-for-scanned-pdfs). Unlimited-OCR (Baidu) is documented there as a future GPU experiment only and is not wired into the core stack.

## Chunking Strategies

The `TextChunker` splits documents into overlapping passages:

### Character-based
Fast, simple. May split mid-sentence.
```python
chunks = chunker.chunk_by_characters(text, chunk_size=512, overlap=50)
```

### Sentence-based (Recommended)
Respects sentence boundaries. Best for most use cases.
```python
chunks = chunker.chunk_by_sentences(text, chunk_size=512, overlap=1)
```

### Paragraph-based
Preserves paragraph structure. Good for well-formatted documents.
```python
chunks = chunker.chunk_by_paragraphs(text, max_chunk_size=1024)
```

### Token-based
Uses the model's tokenizer for precise context window management.
```python
chunks = chunker.chunk_by_tokens(text, chunk_size=256, tokenizer=llm_client)
```

### Choosing Chunk Size

| Chunk Size | Trade-off |
|-----------|-----------|
| Small (128-256) | More precise retrieval, but may lose context |
| Medium (512) | Good balance (recommended starting point) |
| Large (1024+) | More context per chunk, but may dilute relevance |

**Overlap** ensures that information at chunk boundaries isn't lost. 10-20% overlap is typical.

## Prompt Engineering for RAG

### Faithful Generation

The default RAG system prompt is hardened to reduce hallucination by requiring source citations and keeping entities separate. The pipeline also lowers the default generation temperature to `0.2` so answers stay close to the retrieved context.

Key instructions in the default prompt:

- Cite every factual claim with the corresponding source number, e.g. `[1]`, `[2]`.
- Keep people, organizations, dates, and facts separate; do not conflate information from different sources.
- If the context does not contain enough information to answer, say so clearly.
- Do not invent, assume, or combine facts that are not supported by the context.

### Domain-Key Resolution

The pipeline accepts either a domain key (`default`, `legal`, `medical`) or custom system prompt text. Domain keys are resolved from `config/prompt_templates.yaml` before the prompt is sent to the LLM.

```mermaid
flowchart LR
    A[system_prompt = "default"] --> B{RAGPromptTemplate.resolve_system_prompt}
    B -->|known key| C[Load YAML prompt text]
    B -->|custom text| D[Pass through unchanged]
    B -->|None| E[Load default YAML prompt]
    C --> F[Format RAG prompt]
    D --> F
    E --> F
```

```python
from src.prompt_engineering.templates import RAGPromptTemplate

template = RAGPromptTemplate()

# Domain key is expanded to the full YAML prompt
prompt = template.format_rag_prompt(
    query="What is HIPAA?",
    context=context,
    system_prompt="default",
)

# Custom text is passed through unchanged
prompt = template.format_rag_prompt(
    query="What is HIPAA?",
    context=context,
    system_prompt="You are a compliance auditor.",
)
```

### Templates

```python
from src.prompt_engineering.templates import RAGPromptTemplate

template = RAGPromptTemplate()
prompt = template.format_rag_prompt(query="What is HIPAA?", context=context)
```

Domain-specific system prompts (legal, medical) adjust the LLM's behavior.

### Few-Shot Examples

```python
from src.prompt_engineering.few_shot import FewShotRAG

few_shot = FewShotRAG()
prompt = few_shot.format_with_examples(query, context, task_type="legal")
```

### RAG Chains

- **retrieve_and_generate**: Single-step (default)
- **iterative_retrieval**: Multi-round refinement
- **summarize_then_answer**: For long contexts

## Document Summarization

Standard RAG retrieval fails for "summarize this document" requests — semantic search returns chunks similar to the query phrase, not the document's most important content. The solution is **map-reduce summarization**, which processes every chunk in the collection.

```mermaid
flowchart TD
    A[Get all chunks from vector store] --> B[Split into batches of 10]
    B --> C[Map: Summarize each batch independently]
    C --> D[Collect partial summaries]
    D --> E[Reduce: Combine into final summary]
    E --> F[Stream final summary to UI]

    style C fill:#2d6,stroke:#183,color:#fff
    style E fill:#26d,stroke:#139,color:#fff
```

### How It Works

1. **Map phase** — each batch of chunks is summarized independently using `summarize_chunk` prompts
2. **Reduce phase** — all partial summaries are combined into a single coherent summary with `summarize_final`
3. **Streaming** — the final reduce call streams token-by-token to the UI for responsive feedback

Trigger it from the app via the **Summarize Document** button, or call the pipeline directly:

```python
from src.rag.pipeline import RAGPipeline

pipeline = RAGPipeline(...)
for chunk in pipeline.summarize_document(batch_size=10, max_batches=20):
    print(chunk, end="", flush=True)
```

A `max_batches=20` cap prevents the reduce step from overflowing the LLM's context window on very large collections.

## Caching

Both embedding and response caches use SQLite for persistence:

```python
from src.utils.cache import EmbeddingCache

cache = EmbeddingCache(cache_dir="data/cache")
cached = cache.get("text", "model-name")
if cached is None:
    embedding = embedder.embed_query("text")
    cache.set("text", "model-name", embedding)
```

## Code Reference

- `src/rag/ingestion.py` - Document loading
- `src/rag/ocr.py` - Optional local OCR (Tesseract / ocrmypdf)
- `src/rag/chunker.py` - Text chunking
- `src/rag/retriever.py` - Retrieval logic
- `src/prompt_engineering/templates.py` - RAG prompts
- `src/prompt_engineering/few_shot.py` - Few-shot examples
- `src/prompt_engineering/chainer.py` - Multi-step chains
- `src/utils/cache.py` - Embedding and response caching

## References

- **RAG (original paper)** - Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS 2020. [arXiv:2005.11401](https://arxiv.org/abs/2005.11401)
- **Sentence Transformers** - [Official Docs (SBERT.net)](https://sbert.net/) | [Pretrained Models](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html)
- **Cosine Similarity** - [Wikipedia](https://en.wikipedia.org/wiki/Cosine_similarity)
- **pypdf** - [Official Docs](https://pypdf.readthedocs.io/) | [GitHub](https://github.com/py-pdf/pypdf)
- **python-docx** - [Official Docs](https://python-docx.readthedocs.io/) | [Quickstart](https://python-docx.readthedocs.io/en/latest/user/quickstart.html)
- **ocrmypdf** - [Official Docs](https://ocrmypdf.readthedocs.io/) | [GitHub](https://github.com/ocrmypdf/OCRmyPDF)
- **Tesseract** - [GitHub](https://github.com/tesseract-ocr/tesseract)
- **Unlimited-OCR (future optional GPU)** - [baidu/Unlimited-OCR](https://github.com/baidu/Unlimited-OCR) | [arXiv:2606.23050](https://arxiv.org/abs/2606.23050)
