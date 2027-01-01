# RAG-404: Offline-First RAG Learning Project

A privacy-first, fully offline Retrieval-Augmented Generation system built as a **hands-on learning project** for professionals who cannot send confidential documents to cloud-based AI providers.

See it at work (83 seconds, no sound). A local AI model answers questions about three made-up documents:

https://github.com/user-attachments/assets/db0048a5-ec33-4c45-b314-c5b01bf5ffae

## The Problem

Lawyers, doctors, and other professionals often cannot upload confidential case files or patient records to cloud chat tools. Privacy and privilege rules force a choice between **confidentiality and productivity**. RAG-404 explores eliminating that trade-off for learning and local prototyping — everything runs on your machine after models are downloaded.

This project does **not** claim regulatory certification (HIPAA or otherwise). It demonstrates local RAG architecture; organizational policy and compliance remain your responsibility. See [docs/privacy.md](docs/privacy.md).

## How It Works

```mermaid
flowchart LR
    A[Documents\nPDF, DOCX, TXT, MD] --> B[Chunking\nSplit into passages]
    B --> C[Embedding\nSentence Transformers]
    C --> D[(Vector Store\nChromaDB)]
    D --> E[Retrieval\nSimilarity search]
    E --> F[Local LLM\nOllama / llama.cpp]
    F --> G[Answer or summary\nWith source citations]
```

All processing happens on your machine. After initial model download, the system is designed to operate with **zero network connectivity** for core RAG (optional cloud evaluation judges stay off by default).

## Capabilities

- **Question answering** over uploaded documents with source citations in the UI
- **Evaluation results** in the web page: basic and full pipeline side by side, with sample counts and warnings
- **Compare view** in the demo: one question answered by both pipelines, with sources and time
- **Document summarization** of the whole document (map-reduce), with progress, next to each stored document
- **Collections** that keep documents apart, for example one per client
- **Model menu** beside the question: any installed local model. The page names the AI model while it writes and with every answer
- **Answer settings** in the page: temperature, answer length, number of text parts and least match
- Dual local LLM backends: **Ollama** and **llama.cpp**
- Optional local OCR for scanned PDFs (Tesseract/`ocrmypdf`, off by default)

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| LLM Inference | Ollama / llama.cpp | Run quantized language models locally |
| Embeddings | Sentence Transformers | Convert text to vector representations |
| Vector Store | ChromaDB | Store and search document embeddings (telemetry disabled) |
| Sparse Retrieval | BM25 (rank-bm25) | Keyword matching for exact terms |
| Re-ranking | Cross-Encoder (sentence-transformers) | Re-score candidates for precision |
| UI | Next.js + TypeScript page, served by FastAPI | Everything on `http://127.0.0.1:8404` |
| Language | Python 3.10+ | Core application logic |

## Advanced RAG Features

All features are config-driven and **disabled by default**. In the [legal baseline](docs/lessons.md#legal-baseline-judged-with-notes-2026-12-24) (19 questions, three runs), all features together were not more correct than the basic setup, and took about twice as long. Both answer factual questions well and are weak on broad analytical ones. That is one document, so enable features deliberately and measure. Details: [Module 4](docs/module4_retrieval_system.md).

| Feature | Module | Description |
|---------|--------|-------------|
| Hybrid Search | `src/rag/bm25_retriever.py` | Fuse BM25 (keyword) + dense (semantic) retrieval via Reciprocal Rank Fusion (RRF) |
| Cross-Encoder Re-ranking | `src/rag/reranker.py` | Fetch 20 candidates, re-score them with joint query-doc encoding and keep the best 5 |
| Query Rewriting | `src/rag/query_rewriter.py` | Rewrite follow-up questions into standalone search queries |
| HyDE | `src/rag/hyde.py` | Embed a hypothetical answer instead of the raw query for denser recall |
| Document Summarization | `src/rag/pipeline.py` | Map-reduce summary over all chunks of a document |
| Stateful RAG | `src/rag/chat_history.py` | Include the newest part of the conversation that fits in generation prompts, and say when older messages were left out |
| Question Guard (off by default, switch on the page) | `src/rag/question_guard.py` | Refuse questions that order the model to ignore its sources |
| Footnote Detection (off by default) | `src/rag/pdf_regions.py` | Keep footnotes in PDFs apart from the main text and mark them as such |
| Document Guard (off by default) | `src/rag/document_guard.py` | Remove sentences in documents that give orders to an AI, and tell the user |
| Document Types (suggestion off by default) | `src/rag/document_types.py` | Label each document, such as judgment or study; the local model can suggest it, the user can correct it, and a question can be limited to chosen types |
| Document Marks | `src/rag/document_marks.py` | Tell the model which document each passage comes from, so it does not mix up two cases or patients |
| Named Cases | `src/rag/document_names.py` | A question that names a stored court case is answered from that judgment only |
| Token Counts | `src/llm/usage.py` | Show under each answer how much the model read and wrote, its speed and how full its context was; warn if text did not fit |
| Prompt Injection Defense | `src/rag/input_sanitizer.py` | Strip injection patterns from user queries and document content |
| Faithful Generation Defaults | `config/prompt_templates.yaml`, `src/rag/pipeline.py` | Hardened system prompt with source citations; default temperature `0.2` |
| Recursive Chunking | `src/rag/chunker.py` | Split by paragraph→line→sentence→word hierarchy |
| Semantic Chunking | `src/rag/chunker.py` | Group sentences by embedding similarity at topic boundaries |

## Project Structure

```
rag-404/
├── apps/
│   ├── backend-py/       # Python project with its own .venv
│   │   ├── api/          # FastAPI layer over RAGPipeline
│   │   ├── src/          # RAG, LLM, evaluation and utility code
│   │   ├── config/       # YAML configuration files
│   │   ├── scripts/      # Setup, checks and helper scripts
│   │   ├── tests/        # Unit and integration tests
│   │   ├── examples/     # Runnable example scripts
│   │   └── notebooks/    # Interactive Jupyter notebooks
│   └── frontend-ts/      # Next.js static web page
├── data/                 # Runtime data (cache, embeddings, outputs)
├── models/               # Downloaded model files (gitignored)
├── docs/                 # Module documentation
└── tasks/                # Sprint task system
```

Paths such as `src/`, `config/` and `scripts/` in this file and in `docs/` are relative to `apps/backend-py/`. `data/` and `models/` are in the repository root.

## Learning Modules

This repository is organized into **5 learning modules**, each with code, documentation, notebooks, and examples:

1. **Quantization Fundamentals** — Understand how quantization enables running LLMs on consumer hardware
2. **Running LLMs Locally** — Load and run quantized models with Ollama and llama.cpp
3. **RAG Pipeline Basics** — Document ingestion, chunking, embedding, and retrieval
4. **Building the Retrieval System** — ChromaDB, pipeline orchestration, hybrid/HyDE/re-ranking
5. **App and Deployment** — Local web app over FastAPI, with Docker deployment

## Getting Started

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai) installed (recommended backend)
- 8GB+ RAM (16GB recommended)
- Node.js 24 and pnpm 10.28 (`package.json` pins `pnpm@10.28.0`) to build or repair the web page and for `--dev`; a built page can still be served without them

### Quick Start

Clone the repository:

```bash
git clone https://github.com/neoncircuit/rag-404.git
```

Change into the project directory:

```bash
cd rag-404
```

Create the virtual environment and install the dependencies:

```bash
python3 apps/backend-py/scripts/setup.py
```

Pull a model with Ollama:

```bash
ollama pull qwen2.5:7b
```

Launch the finished web app on `http://127.0.0.1:8404` (repairs the environment, starts Ollama, builds the page if it changed):

```bash
./run.sh
```

The page has five colour schemes and a light, dark or system mode; choose them under **Settings**, and the browser remembers them. The sidebar lists your chats, which are gone after a reload. Add, preview and delete documents under **Documents** at the top right. **Results** shows your evaluation runs; a fresh clone has none until you run one (see [docs/evaluation.md](docs/evaluation.md#running-an-evaluation)).

Start it for a demo. This also opens a `demo` collection with the sample article, loads the models, keeps them loaded and tests one question; wait for "Demo ready" (see [docs/setup_guide.md](docs/setup_guide.md#prepare-a-demo)). [docs/demo_script.md](docs/demo_script.md) says what to show and say:

```bash
./run.sh --demo
```

Slides for five minutes before the demo are in [docs/deck/index.html](docs/deck/index.html): download the repository and open the file in a browser. What to say is in [docs/deck_notes.md](docs/deck_notes.md).

Develop with live reload: the API runs on 8404 and the live page on `http://127.0.0.1:8405` (`pnpm dev`, run inside `apps/frontend-ts/`, does the same):

```bash
make dev
```

Validate/repair the environment without launching (also checks frontend packages, does not build):

```bash
./run.sh --check
```

### Docker

Start the web app with Docker Compose on `http://127.0.0.1:8404`:

```bash
docker compose up
```

The container reaches Ollama on the host at `http://host.docker.internal:11434`.

### Pre-Push Checks

Run the same format, lint, and test checks as CI before pushing:

```bash
apps/backend-py/.venv/bin/python apps/backend-py/scripts/check.py           # run all checks
apps/backend-py/.venv/bin/python apps/backend-py/scripts/check.py --fix     # auto-fix issues first
```

## Privacy Posture

- Document Q&A and summarization are designed to stay on your machine when using local backends
- No cloud API keys required for core RAG
- ChromaDB anonymous telemetry is disabled in code (`anonymized_telemetry=False`)
- Optional Docker network isolation for air-gap experiments
- See [docs/privacy.md](docs/privacy.md) — no compliance certification claimed
