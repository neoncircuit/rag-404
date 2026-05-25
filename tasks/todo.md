# RAG-404 Development Todo

## Infrastructure
- [x] CI/CD Pipeline — GitHub Actions with Lint + Test + Build + Release
- [x] Cross-platform setup script (Linux/Windows/macOS)
- [x] Local pre-push checks (`scripts/check.py`) — mirrors CI locally
- [x] Docker Compose port fallback (`8501-8600:8501`)
- [x] Service name correction (`rag-app` → `rag-404`)
- [x] Auto `.venv` activation via direnv (`.envrc` + `.python-version`)
- [x] `ruff` in `requirements.txt`
- [x] `pytest.ini` with `integration` marker for live-Ollama tests

## Code Quality
- [x] Docstring reformatting — all 52 Python files to project standard
- [x] CLAUDE.md initialization — project context, architecture, conventions
- [x] Code quality audit — fixed 15 missing type hints, 16 missing docstrings

## Documentation
- [x] Copy-pastable terminal commands across all docs
- [x] Mermaid flow diagrams in all documentation
- [x] References to official sources in all 8 doc files
- [x] Manual testing guide (`docs/testing_with_real_documents.md`)

## Chunking
- [x] Recursive chunking — `TextChunker.chunk_recursive()` splits by paragraph→sentence→char hierarchy
- [x] Semantic chunking — `TextChunker.chunk_semantic()` groups sentences by embedding similarity
- [x] Pipeline chunk strategy dispatch — `RAGPipeline._chunk_by_strategy()` with config-driven selection

## Retrieval & Ranking
- [x] Hybrid search (BM25 + dense + RRF) — `BM25Retriever` + `fuse_rrf` in `src/rag/bm25_retriever.py`
- [x] Cross-encoder re-ranker — `CrossEncoderReranker` on top-K candidates in `src/rag/reranker.py`

## Query Processing
- [x] Query rewriting — multi-turn via `QueryRewriter` in `src/rag/query_rewriter.py`
- [x] HyDE — hypothetical document embeddings for vague queries in `src/rag/hyde.py`
- [x] Stateful RAG — conversation history in generation prompt via `format_conversational()`
- [x] Prompt injection defense — `InputSanitizer` in `src/rag/input_sanitizer.py`

## Features
- [x] Model selector in Streamlit sidebar — `src/app/components.py:render_model_selector()`
- [x] Summarization chain — map-reduce in `src/rag/pipeline.py`, prompts in `src/prompt_engineering/`
- [x] Real document testing infrastructure — synthetic fixtures + public domain download script + integration tests
- [x] Ollama setup in WSL — native install, mistral model pulled

## MLflow Tracking
- [x] Add `mlflow>=2.0.0` to `requirements.txt`
- [x] Add mlflow config section to `config/model_config.yaml` (disabled by default)
- [x] Add `MLFLOW_TRACKING_URI` to `.env.example` and `config/__init__.py` env var override
- [x] Create `src/utils/mlflow_client.py` — connectivity client with graceful degradation
- [x] Create `tests/test_mlflow_client.py` — 16 mock-based tests (all passing)
- [x] Create `scripts/test_mlflow_connection.py` — standalone connectivity verification
- [x] Verify connectivity to shared MLflow container at `localhost:5000` — rag-404 experiment created
- [x] Wire MLflow into `RAGPipeline.__init__()` — optional `mlflow_client` param, auto-creates from config
- [x] Add MLflow logging to `query()` — params (model, temperature, retrieval settings) + metrics (latency, scores, tokens)
- [x] Add MLflow logging to `query_stream()` — same params/metrics, adapted for generator pattern
- [x] Add MLflow logging to `ingest()` — params (chunk_size, strategy) + metrics (docs, chunks, embeddings, time)
- [x] Add MLflow logging to `summarize_document()` — params (batch_size, chunks) + metrics (batches, time)
- [x] Create `tests/test_mlflow_pipeline_integration.py` — 7 tests, all passing
- [x] Full test suite: 237 passed, 0 regressions
- [x] End-to-end verification — ingest + query runs confirmed in MLflow UI with full params/metrics
- [x] Setup script updated with `check_mlflow()` connectivity check
- [x] Docs updated — architecture.md, setup_guide.md, lessons.md, todo.md

## Remaining
- [x] Verify Streamlit app loads pipeline end-to-end — HTTP 200, pipeline init + model load confirmed
- [x] LLM-as-a-judge evaluation pipeline — `src/eval/` package with 3 judge backends (Ollama, Gemini, Anthropic) + `src/rag/evaluator.py` orchestrator + MLflow integration — 294 tests passing
- [x] Fix 7 pre-existing test failures in `test_embedding_client.py` and `test_llm_client.py` (stale `@patch` paths + missing `get_sentence_embedding_dimension` mock)
- [x] Migrate Gemini judge from `google-generativeai` (deprecated) to `google-genai` SDK
- [x] Add Vertex AI Express Mode support to Gemini judge — `vertexai=True` with region-specific `http_options`
- [x] Update default Gemini judge model from `gemini-2.0-flash` to `gemini-2.5-flash` (required for `asia-southeast1` region)
- [x] Per-backend model config in `model_config.yaml` — each judge has its own model + settings sub-section
- [x] Live health check verified — Gemini judge via Vertex AI Express Mode returns `True` with end-to-end scoring confirmed
- [x] End-to-end RAG evaluation on mock court document (`mock_motion_to_dismiss.txt`) — ingest + query + Gemini judge scoring
- [x] End-to-end RAG evaluation on real court document (`1487-1994-sjls-jul-171.pdf`) — compared Mistral vs Qwen, basic vs full features (hybrid + reranking + recursive chunking) — findings documented in lessons.md
- [x] Default model update from Mistral to Qwen 2.5 7B pending — Qwen scored 44/45 vs Mistral's 41/45 on legal domain evaluation

## Medical Domain Evaluation
- [x] Add 2 public domain medical documents to download script (CDC opioid prescribing, CDC antibiotic resistance)
- [x] Create `scripts/eval_medical.py` evaluation script
- [ ] Run medical evaluation (Qwen basic vs full features)
- [ ] Document medical evaluation findings in `tasks/lessons.md`

## Security Hardening (4-Layer Defense)
- [x] Add security exceptions to `src/handlers/error_handler.py` (SecurityValidationError, ContentSanitizationError, OutputValidationError)
- [x] Add `security:` config section to `config/model_config.yaml` with per-layer toggles
- [x] Create `src/utils/security_logger.py` — structured JSONL audit logger
- [x] Layer 1: Create `src/rag/content_validator.py` — ingestion-time validation (HTML stripping, hidden Unicode, injection scoring)
- [x] Layer 2: Extend `src/rag/input_sanitizer.py` with `injection_score()` and `sanitize_chunks()`; create `src/rag/retrieval_filter.py`
- [x] Layer 3: Create `src/rag/context_assembler.py` — delimiter tags, security framing, prompt hardening; update `config/prompt_templates.yaml`
- [x] Layer 4: Create `src/rag/output_validator.py` — injection influence, topic divergence, exfiltration checks
- [x] Wire all 4 layers into `src/rag/pipeline.py` (ingest, query, query_stream)
- [x] Security tests — 80 new tests across 5 new files + 1 extended (364 total passed, 0 regressions)
- [x] Update module exports in `src/rag/__init__.py`
- [x] Ruff lint check — all clean

## Discovered Issues

- **WSL ↔ Windows Ollama networking**: `OLLAMA_HOST=0.0.0.0` needed on Windows side for WSL to connect. Cleaner to install Ollama natively in WSL.
- **Duplicate Ollama models**: Windows and WSL Ollama store models separately. Uninstalled Windows copy to avoid ~78 GB duplication.
- **Embedding model first-run download**: `all-MiniLM-L6-v2` (~80 MB) downloads on first pipeline init. Not pre-bundled.
- **HuggingFace 404s are normal**: `sentence-transformers` checks for optional files (`adapter_config.json`, `chat_template.jinja`, etc.) that return 404. These are harmless.
- **CourtListener API snippets are truncated**: The search API returns only ~500 chars per opinion. Full text requires the opinions detail endpoint or a free API token. Downloaded test opinions may be shorter than expected.
- **9 pre-existing test failures in `test_real_documents.py`**: integration tests requiring a running Ollama instance. 237/246 tests pass in mock mode.
- **Reranker can promote wrong chunks in legal documents**: cross-encoder reranking surfaced footnote sections over primary case analysis, causing faithfulness to drop from 5/5 to 1/5. Not safe to enable by default for legal domain without per-query routing.
- **Vertex AI rate limiting**: `gemini-2.5-flash` in `asia-southeast1` hits 429 after ~20 rapid-fire calls. Judge needs retry logic with exponential backoff for batch evaluation runs.
