# RAG-404: Offline-First RAG System

A privacy-first, fully offline Retrieval-Augmented Generation system built for professionals who cannot send sensitive documents to cloud-based AI providers.

## The Problem

Lawyers cannot upload case files to ChatGPT due to HIPAA violations. Doctors cannot use AI for patient records. Privacy regulations force anyone with sensitive documents to choose between **privacy and productivity**. RAG-404 eliminates that choice -- everything runs locally, nothing leaves your machine.

## How It Works

```mermaid
flowchart LR
    A[Documents\nPDF, DOCX, TXT, MD] --> B[Chunking\nSplit into passages]
    B --> C[Embedding\nSentence Transformers]
    C --> D[(Vector Store\nChromaDB)]
    D --> E[Retrieval\nSimilarity search]
    E --> F[Local LLM\nOllama / llama.cpp]
    F --> G[Answer\nWith source citations]
```

All processing happens on your machine. After initial model download, the system operates with **zero network connectivity**.

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| LLM Inference | Ollama / llama.cpp | Run quantized language models locally |
| Embeddings | Sentence Transformers | Convert text to vector representations |
| Vector Store | ChromaDB | Store and search document embeddings |
| Sparse Retrieval | BM25 (rank-bm25) | Keyword matching for exact terms |
| Re-ranking | Cross-Encoder (sentence-transformers) | Re-score candidates for precision |
| UI | Streamlit | Desktop chat interface |
| Language | Python 3.10+ | Core application logic |

## Advanced RAG Features

All features are config-driven and disabled by default for backward compatibility.

| Feature | Module | Description |
|---------|--------|-------------|
| Hybrid Search | `src/rag/bm25_retriever.py` | Fuse BM25 (keyword) + dense (semantic) retrieval via RRF |
| Cross-Encoder Re-ranking | `src/rag/reranker.py` | Re-score top-K candidates with joint query-doc encoding |
| Query Rewriting | `src/rag/query_rewriter.py` | Rewrite follow-up questions into standalone search queries |
| HyDE | `src/rag/hyde.py` | Embed hypothetical answers instead of raw queries for better recall |
| Stateful RAG | `src/rag/pipeline.py` | Include conversation history in generation prompts |
| Prompt Injection Defense | `src/rag/input_sanitizer.py` | Strip injection patterns from user queries and document content |
| Recursive Chunking | `src/rag/chunker.py` | Split by paragraph→sentence→word hierarchy |
| Semantic Chunking | `src/rag/chunker.py` | Group sentences by embedding similarity at topic boundaries |

## Project Structure

```
rag-404/
├── src/
│   ├── llm/              # Local LLM backends (Ollama + llama.cpp)
│   ├── rag/              # RAG pipeline (ingestion, chunking, retrieval)
│   ├── prompt_engineering/ # RAG prompt templates and chaining
│   ├── quantization/     # Quantization fundamentals and benchmarks
│   ├── app/              # Streamlit desktop application
│   ├── utils/            # Logging, caching, resource monitoring
│   └── handlers/         # Error handling
├── config/               # YAML configuration files
├── data/                 # Runtime data (cache, embeddings, outputs)
├── models/               # Downloaded model files (gitignored)
├── docs/                 # Module documentation
├── examples/             # Runnable example scripts
├── notebooks/            # Interactive Jupyter notebooks
├── tests/                # Unit and integration tests
└── scripts/              # Helper scripts (model download, setup)
```

## Modules

This project is organized into 5 learning modules, each with code, documentation, notebooks, and examples:

1. **Quantization Fundamentals** - Understand how quantization enables running LLMs on consumer hardware
2. **Running LLMs Locally** - Load and run quantized models with Ollama and llama.cpp
3. **RAG Pipeline Basics** - Document ingestion, chunking, embedding, and retrieval
4. **Building the Retrieval System** - Production ChromaDB integration and pipeline orchestration
5. **Desktop App Deployment** - Streamlit UI with Docker deployment

## Getting Started

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai) installed (recommended backend)
- 8GB+ RAM (16GB recommended)

### Quick Start

Clone the repository:
```bash
git clone https://github.com/your-org/rag-404.git
```

Change into the project directory:
```bash
cd rag-404
```

Install project dependencies:
```bash
pip install -r requirements.txt
```

Pull a model with Ollama:
```bash
ollama pull mistral
```

Launch the app (auto-selects an available port):
```bash
python examples/streamlit_launcher.py
```

### Docker

Start the application using Docker Compose:

```bash
docker compose up
```

### Pre-Push Checks

Run the same format, lint, and test checks as CI before pushing:

```bash
python scripts/check.py           # run all checks
python scripts/check.py --fix     # auto-fix issues first
```

## Privacy Guarantee

- All data stays on your machine
- No API keys required
- No telemetry or usage tracking
- Optional Docker network isolation for full air-gap operation
- See [docs/privacy_compliance.md](docs/privacy_compliance.md) for HIPAA considerations
