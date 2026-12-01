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
- [x] Default model update from Mistral to Qwen 2.5 7B — Qwen scored 44/45 vs Mistral's 41/45 on legal domain evaluation

## Medical Domain Evaluation
- [x] Add 2 public domain medical documents to download script (CDC opioid prescribing, CDC antibiotic resistance)
- [x] Create `scripts/eval_medical.py` evaluation script
- [x] Run medical evaluation (Qwen basic vs full features)
- [x] Document medical evaluation findings in `tasks/lessons.md`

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

## Active: Reduce RAG Hallucination (Prompt Hardening + Temperature)

- [x] Harden default RAG system prompt in `config/prompt_templates.yaml`
- [x] Add `resolve_system_prompt()` to `src/prompt_engineering/templates.py`
- [x] Lower default RAG temperature from 0.7 to 0.2 (pipeline, UI state, config)
- [x] Update tests for prompt resolution and temperature default
- [x] Update documentation (module3, module5, README)
- [x] Run verification tests and confirm no regressions

### Review
- Default system prompt now requires source citations, entity separation, and refuses when context is insufficient.
- Domain keys (`default`, `legal`, `medical`) are resolved from YAML before formatting; custom prompts pass through unchanged.
- Default generation temperature lowered to `0.2` in `RAGPipeline.query()`, `query_stream()`, `src/app/state.py`, and `config/model_config.yaml`.
- Added 9 new unit tests across `tests/test_templates.py` and `tests/test_pipeline.py`; updated MLflow temperature assertion.
- `ruff check` and `ruff format --check` pass on all changed Python files.
- Full unit suite: **373 passed, 0 regressions** (integration/Ollama tests excluded).

## Repository-wide lint cleanup

- [x] Fix remaining `ruff` B904 errors — add `raise ... from e` / `from None` in all exception handlers.
- [x] Fix remaining `ruff` B905 errors — add explicit `strict=` to `zip()` calls in `chunker`, `retriever`, and `vectorstore`.
- [x] Fix `ruff` E731 — convert lambda assignment in `token_counter.py` to a nested `def`.
- [x] Fix `ruff` F841 unused locals in `setup.py`, `test_chunker.py`, `test_llm_client.py`, `test_mlflow_client.py`.
- [x] Fix `ruff` B017 — replace blind `pytest.raises(Exception)` with specific `GGUFValidationError`.
- [x] Fix `ruff` E741 ambiguous variable names in `tests/test_real_documents.py`.
- [x] Run `ruff check .` and `ruff format --check .` — all clean.
- [x] Run `python scripts/check.py` — format, lint, and unit tests all pass.

### Review

- Exception wrappers now chain causes explicitly, preserving tracebacks for debugging.
- `zip()` calls that iterate over paired result lists now use `strict=True` to catch length mismatches early.
- Test assertions are more specific and variable names are unambiguous.
- Full unit suite: **368 passed, 23 deselected (integration tests), 0 regressions**.
- Legal evaluation integration tests pass offline: `pytest tests/test_eval_legal.py -v -m integration`.

## Discovered Issues

- **WSL ↔ Windows Ollama networking**: `OLLAMA_HOST=0.0.0.0` needed on Windows side for WSL to connect. Cleaner to install Ollama natively in WSL.
- **Duplicate Ollama models**: Windows and WSL Ollama store models separately. Uninstalled Windows copy to avoid ~78 GB duplication.
- **Embedding model first-run download**: `all-MiniLM-L6-v2` (~80 MB) downloads on first pipeline init. Not pre-bundled.
- **HuggingFace 404s are normal**: `sentence-transformers` checks for optional files (`adapter_config.json`, `chat_template.jinja`, etc.) that return 404. These are harmless.
- **CourtListener API snippets are truncated**: The search API returns only ~500 chars per opinion. Full text requires the opinions detail endpoint or a free API token. Downloaded test opinions may be shorter than expected.
- **9 pre-existing test failures in `test_real_documents.py`**: integration tests requiring a running Ollama instance. 237/246 tests pass in mock mode.
- **Reranker can promote wrong chunks in legal documents**: cross-encoder reranking surfaced footnote sections over primary case analysis, causing faithfulness to drop from 5/5 to 1/5. Not safe to enable by default for legal domain without per-query routing.
- **Vertex AI rate limiting**: `gemini-2.5-flash` in `asia-southeast1` hits 429 after ~20 rapid-fire calls. Judge needs retry logic with exponential backoff for batch evaluation runs.

## Project Root Launcher

- [x] Create `run.sh` at project root that auto-repairs environment before launching Streamlit
- [x] Add `--check` mode to validate/repair without launching
- [x] Update `README.md` to reference `./run.sh`
- [x] Update `docs/setup_guide.md` launch section to reference `./run.sh`
- [x] Update `docs/testing_with_real_documents.md` manual launch section to reference `./run.sh`
- [x] Verify `./run.sh --check` passes and `python scripts/check.py` passes

### Review

- `run.sh` locates the project root via `cd $(dirname "$0")`, so it works from any working directory.
- It finds Python 3.10+, ensures `.venv` exists, reinstalls `requirements.txt` if core imports fail, creates required directories, sources `.env`, reads the default Ollama model from `config/model_config.yaml`, starts Ollama if needed, pulls the model if missing, finds an available port, and launches `src/app/streamlit_app.py`.
- `./run.sh --check` repaired a missing `mistral` model and exited cleanly.
- Full unit suite after doc changes: **368 passed, 23 deselected, 0 regressions**.

## Active: Fix RAG failure on simple factual questions from court documents

- [x] Reproduce symptom with synthetic court document
- [x] Add PDF extraction quality warnings to `src/rag/ingestion.py`
- [x] Create diagnostic script `scripts/diagnose_rag.py`
- [x] Add extraction preview panel to Streamlit upload widget in `src/app/components.py`
- [x] Add unit tests for `DocumentLoader.assess_pdf_quality()`
- [x] Update fallback message to point users to extraction preview and confidence threshold
- [x] Add `--min-confidence` flag to `scripts/diagnose_rag.py`
- [x] Run `ruff check` on changed files
- [x] Run non-integration test suite — **385 passed, 16 deselected, 0 regressions**
- [x] Run targeted pipeline/ingestion tests — **40 passed, 0 regressions**

### Next Steps
- Ask user to run `scripts/diagnose_rag.py` on the failing court document if issue persists.
- Consider optional OCR guidance for scanned/image PDFs.

---

## Active: Competitive analysis → offline-safe improvements

**Source**: LinkedIn medical RAG chatbot ([humayun-mhk/Medical-Chatbot-RAG-LLM](https://github.com/humayun-mhk/Medical-Chatbot-RAG-LLM)) resolved from `https://lnkd.in/eMCgReke`.

**Constraint reminder**: Adopt conceptual UX/eval/safety ideas only. Do **not** adopt LangChain, Pinecone, OpenAI, AWS-secret-in-runtime CI, or any cloud LLM/vector path for core inference.

### Analysis complete (check-in — do not implement until approved)

- [x] Resolve LinkedIn short URL → GitHub repo
- [x] Review other project's README, `app.py`, `store_index.py`, `src/helper.py`, `src/prompt.py`, CI
- [x] Map against rag-404 README, docs, `src/rag/`, `src/app/`, `src/eval/`, `src/llm/`, eval scripts, Docker/CI
- [x] Write prioritized offline-safe improvement plan below

### Findings summary

| Area | LinkedIn project (actual code) | rag-404 today |
|------|--------------------------------|---------------|
| LLM | OpenAI `gpt-4o` via LangChain | Ollama + llama.cpp dual backend |
| Vectors | Pinecone cloud | Local ChromaDB |
| Embeddings | HF `all-MiniLM-L6-v2` via LangChain | Same model, local Sentence Transformers |
| Framework | LangChain retrieval + stuff chain | From-scratch pipeline |
| UI | Flask chat | Streamlit desktop |
| Deploy | Docker → AWS ECR/EC2 with API keys in env | Local Docker Compose + air-gap option |
| CI | Build/push deploy only | Lint + multi-OS/Python test matrix + release |
| Retrieval | Similarity `k=3` only | Dense + optional BM25/RRF, HyDE, rewrite, rerank, confidence threshold |
| Safety | README claims; code is a short medical prompt | 4-layer injection defense + privacy docs |
| Eval | README claims Precision/Recall/MRR/NDCG; no harness in repo | LLM-as-judge + Precision/Recall/MRR + medical/legal scripts |
| Citations | Prompt says use context; UI returns answer string only | Prompt citations + **Streamlit source panel** via `query_stream` side-channel |

**Do not adopt**: LangChain, LlamaIndex, Pinecone, OpenAI/Anthropic/Cohere for core RAG, cloud vector DBs, AWS-only deploy assumptions, shipping API keys into runtime containers, thin “3 sentences max” medical prompt as the primary UX.

### Prioritized improvements (impact × effort) — P0 implemented in whole-project sanity pass

#### P0 — High impact, low–medium effort

- [x] **Source citation panel in Streamlit** — After each answer, show expandable retrieved chunks with source path, page, and score. Requires `query_stream` to expose sources (callback, side-channel, or non-stream follow-up), not only answer text.
- [x] **Domain disclaimer banners** — When sidebar domain is `medical` or `legal`, show a persistent UI disclaimer (informational only / not legal advice) aligned with `prompt_templates.yaml`.
- [x] **Harden medical/legal system prompts** — Strengthen medical prompt with citation rules, refuse-when-insufficient, and explicit “not clinical advice”; align legal prompt with the hardened default (entity separation, refuse on gaps).

#### P1 — High impact, medium effort

- [ ] **Domain config presets** — Config profiles (e.g. `medical`, `legal`, `default`) that set chunk strategy, hybrid/rerank/HyDE defaults. Medical eval showed “full features” *hurt* factoid queries; presets encode lessons.md findings instead of a global on/off.
- [ ] **Corrective RAG (CRAG) gate** — After retrieval, grade relevance locally (score threshold and/or small local LLM); abstain or rewrite+retry before generation. Builds on existing `min_confidence`.
- [x] **Surface provenance in citations** — Ensure numbered context and UI cite `source` + `page` from ingestion metadata (already stored for PDFs).

#### P2 — Medium impact, medium effort

- [ ] **Add NDCG to `src/eval/retrieval_metrics.py`** — Completes the metric set the other README markets; wire into evaluator aggregates + MLflow.
- [ ] **Human-in-the-loop review affordance** — “Flag for review” / export Q&A + sources JSONL for clinician/lawyer review; local audit trail only.
- [ ] **Optional local domain embeddings via config** — Allow swapping `all-MiniLM-L6-v2` for a locally cached clinical/legal Sentence Transformer; no cloud APIs.
- [ ] **Expand medical eval corpus** — Replace/augment thin antibiotic summary with richer public-domain clinical material so mechanism/classification queries are answerable.

#### P3 — Nice-to-have / later

- [x] **OCR guidance (or optional local OCR)** for scanned PDFs — Documented path + optional `ocrmypdf`/Tesseract (config-gated, not in default deps). Unlimited-OCR deferred as future GPU experiment.
- [ ] **Parent–child chunking** for long medical guidelines (retrieve small, expand parent for context).
- [ ] **Judge retry with exponential backoff** for batch evaluation (Vertex 429s in lessons.md).
- [ ] **Adaptive per-query feature routing** — Skip HyDE/rerank for exact-term medical factoids; enable for vague/analytical queries.

### Explicit non-goals (reject)

- [ ] ~~LangChain / LlamaIndex~~
- [ ] ~~Pinecone or any hosted vector DB~~
- [ ] ~~OpenAI (or other cloud LLM) for answer generation~~
- [ ] ~~AWS ECR/EC2 as the default deployment story~~
- [ ] ~~CI that injects cloud API keys into running app containers~~
- [ ] ~~Flask rewrite~~ (Streamlit stays the desktop UI)
- [ ] ~~Network calls at RAG runtime~~ (eval cloud judges remain optional/opt-in only)

### Review (analysis only)

- The LinkedIn project is a useful **portfolio demo** of cloud RAG + deploy automation; its *implemented* pipeline is thinner than rag-404 (basic k=3 similarity + stuff chain).
- README marketing ideas worth copying **offline**: visible citations/snippets, clinician review loop, retrieval metrics completeness (NDCG), conservative abstention, domain-tuned retrieval.
- rag-404 already leads on privacy, dual local backends, advanced RAG features, security layers, and evaluation harnesses — biggest UX gap is **sources not shown in the chat UI** despite being computed in `query()`.

---

## Active: Baidu Unlimited-OCR → PDF parsing fit analysis

**Source**: LinkedIn/feed claim about [baidu/Unlimited-OCR](https://github.com/baidu/Unlimited-OCR) (open-sourced ~2026-06-22; paper [arXiv:2606.23050](https://arxiv.org/abs/2606.23050)).

**Constraint reminder**: Privacy-first offline RAG. No LangChain/LlamaIndex. No cloud OCR APIs at runtime. Optional extras only — never force heavy vision/serving stacks into the default install or Docker image.

### Analysis complete (check-in — do not implement until approved)

- [x] Fetch Unlimited-OCR README, LICENSE, GitHub metadata, Hugging Face model card
- [x] Map against rag-404 `src/rag/ingestion.py`, pipeline ingest, PDF quality checks, docs, config, Docker
- [x] Cross-check vs existing competitive-analysis P3 OCR item (Tesseract/`ocrmypdf`)
- [x] Write fit verdict + optional integration plan below

### Repo facts verified

| Fact | Verified value |
|------|----------------|
| License | **MIT** (Copyright 2026 Baidu) |
| Params / weights | ~**3.34B** BF16; single safetensors shard ≈ **6.77 GB** on disk (`baidu/Unlimited-OCR`) |
| Release | GitHub created 2026-06-18; public announce ~2026-06-22/23 |
| Local offline after download | **Yes** — Transformers / vLLM / SGLang all run weights locally; first download from HF or ModelScope |
| Official inference paths | (1) Hugging Face `AutoModel` + `trust_remote_code=True` (Python API); (2) vLLM Docker; (3) SGLang OpenAI-compatible HTTP |
| PDF path | **Not native PDF text** — render pages → images via **PyMuPDF (`fitz`)**, then `infer_multi` / multi-image chat |
| Image support | Single-image (`infer`, modes `gundam`/`base`) and multi-page image lists |
| Output | Structured OCR text with `<\|det\|>…` layout markers; post-process strips to readable blocks (markdown-ish plain text) |
| Official VRAM story | BF16 on NVIDIA CUDA (README tested torch 2.10 + CUDA 12.9). Community: ~**12 GB min / 24 GB comfortable** BF16; **8 GB** only with offload/quant/context caps |
| Stack clash with rag-404 | Pins **torch≈2.10**, **transformers≈4.57**, **pymupdf**, optional **vLLM/SGLang** — far heavier than current `pypdf` + Ollama/llama.cpp |

### How rag-404 handles PDFs today

- `DocumentLoader.load_pdf()` uses **pypdf** only — one `Document` per page with `source` / `page` / `total_pages` metadata.
- `assess_pdf_quality()` already flags empty/sparse/partial extraction and tells users to **consider OCR** (no OCR backend wired).
- Streamlit upload preview + `scripts/diagnose_rag.py` surface the same quality signals.
- No pdfplumber/PyMuPDF/Tesseract in `requirements.txt`. Default Docker image is slim CPU Python — no CUDA OCR stack.
- Existing competitive-analysis **P3** already lists: document OCR guidance first; optional local `ocrmypdf`/Tesseract if kept fully offline.

### Fit vs privacy / offline constraints

| Criterion | Verdict |
|-----------|---------|
| Offline after model download | **Pass** — no Baidu cloud required for Transformers path |
| Air-gap Docker default | **Fail if forced** — would balloon image + need GPU; keep OCR out of default `dockerfile` |
| Dual LLM backend (Ollama + llama.cpp) | **Orthogonal** — OCR is ingestion-time, not answer generation; do not fold into `LocalLLMBase` |
| Config-driven | **Pass if optional** — `ingestion.ocr.*` flag, default off |
| HIPAA/privacy | **Pass if local-only** — never call HF Spaces demo or Baidu Cloud OCR with patient/client PDFs |

### Fit verdict: **optional experiment** (not adopt into core; not skip forever)

**Rationale**: Unlimited-OCR’s multi-page layout strengths (table continuity, reading order, headers/footnotes) address real failure modes that `pypdf` cannot fix on scanned or complex legal/medical PDFs. But the dependency/GPU cost violates rag-404’s “minimal local stack” default. Treat it as an **opt-in advanced OCR backend** behind a config flag and optional extras — after (or beside) a lighter Tesseract/`ocrmypdf` path for the common “scanned PDF” case.

### Recommended integration design (if approved later)

1. **Keep `pypdf` as default** in `DocumentLoader.load_pdf()`.
2. **Config** (e.g. in `config/model_config.yaml`):
   - `ingestion.ocr.enabled: false`
   - `ingestion.ocr.backend: none | tesseract | unlimited_ocr`
   - `ingestion.ocr.trigger: never | on_critical | on_warning` (use `assess_pdf_quality` status)
   - `ingestion.ocr.model_path: models/unlimited-ocr` (gitignored; download via setup/script)
3. **Hook point**: after pypdf extract + quality assessment in `ingestion.py`; if trigger fires and backend installed, replace/augment page texts before pipeline security Layer 1.
4. **Unlimited-OCR adapter** (separate module, e.g. `src/rag/ocr_unlimited.py`): lazy-import torch/transformers; PDF→images via PyMuPDF; call `infer_multi`; strip `<|det|>` markers; return page-aligned or doc-level text + metadata (`ocr_backend`, `ocr_model`).
5. **Deps**: `requirements-ocr-unlimited.txt` (or extras) — **never** main `requirements.txt` / default Docker.
6. **Setup**: optional `scripts/download_unlimited_ocr.py` mirroring model download patterns; document air-gap copy into `models/`.
7. **Do not** add vLLM/SGLang as required runtime for rag-404; prefer Transformers Python API for a single-process optional path. Server backends only if a user already runs a local OCR service and we add an HTTP client to `localhost` (still offline).

### Lighter alternatives (keep in scope)

- **Docs-only OCR guidance** (already partially done via quality warnings) — lowest cost.
- **`ocrmypdf` + Tesseract** — CPU-friendly, local, smaller ops surface; covers scanned PDFs without a 3B VLM.
- **pdfplumber / PyMuPDF text** — better native digital-PDF layout than pypdf alone; still fails on pure scans.
- Unlimited-OCR (or DeepSeek-OCR-class models) only when layout quality on multi-column/table PDFs justifies GPU spend.

### Risks and do-nots

- **Do not** add Unlimited-OCR to default `requirements.txt` or base `dockerfile`.
- **Do not** call Hugging Face Spaces / Baidu Cloud OCR with sensitive docs.
- **Do not** block P0 citation/disclaimer work on OCR experiments.
- **Risk**: `trust_remote_code=True` + custom modeling files — pin version, vendor weights locally, review code before air-gap deploy.
- **Risk**: VRAM contention with Ollama/llama.cpp on the same GPU during ingest.
- **Risk**: Dependency bloat / torch version wars with `sentence-transformers` / Chroma.
- **Risk**: Unknown accuracy on English medical/legal PDFs (model marketed multilingual; Baidu/Chinese ecosystem bias possible) — must spike on sample court + CDC docs before adopt.
- **Risk**: Multi-page one-shot may collapse page boundaries; RAG citations need stable `page` metadata — prefer page-batched OCR or map blocks back to pages.

### Interaction with prior P0 items (citations, disclaimers)

- OCR quality **feeds** retrieval/generation quality (better chunks → better answers) but is **orthogonal** to Streamlit source panels and domain disclaimer banners.
- Ship P0 UI/prompt work first; OCR is P2/P3 infrastructure that makes those citations more trustworthy when the PDF was scanned or layout-mangled.

### Prioritized plan (approved: docs + Tesseract; defer Unlimited-OCR)

#### Docs / guidance first

- [x] Extend OCR guidance in `docs/testing_with_real_documents.md` / setup docs: when `assess_pdf_quality` is critical/warning, recommend local OCR (Tesseract/`ocrmypdf`); note Unlimited-OCR as future optional GPU path only.
- [x] Cross-link from Streamlit extraction preview / diagnose script messaging.
- [x] Mermaid flow: PDF → quality check → pypdf vs OCR fallback.

#### Optional experiment A — light local OCR (Tesseract / ocrmypdf)

- [x] Add `ingestion.ocr.*` config (enabled false, backend none|tesseract, trigger on_critical|on_warning|always).
- [x] Implement optional OCR module with lazy import; hook after quality assess in `ingestion.py`.
- [x] Optional deps via `requirements-ocr.txt` / setup extras — not main requirements or Docker.
- [x] Unit tests with mocked OCR callable (no real Tesseract in CI).
- [x] Verify default path unchanged when `ocr.enabled: false`.

#### Optional experiment B — Unlimited-OCR (GPU / advanced) — DEFERRED

- [ ] Air-gap download spike: cache `baidu/Unlimited-OCR` into `models/unlimited-ocr/`; confirm offline Transformers infer on one multi-page PDF.
- [ ] Quality spike on rag-404 fixtures: court PDF + CDC medical PDF — compare pypdf vs Unlimited-OCR (reading order, tables, footnotes) **without** wiring into default ingest.
- [ ] If quality wins: implement optional adapter + config flag as designed above; extras requirements; unit tests with mocked OCR output.
- [ ] Explicit non-goal until proven: vLLM/SGLang inside rag-404 Docker Compose.

### Explicit non-goals (reject for now)

- [x] ~~Unlimited-OCR as default PDF path~~
- [x] ~~Bundling vLLM/SGLang into core stack~~
- [x] ~~Cloud / HF Spaces OCR for production documents~~
- [x] ~~Replacing Ollama/llama.cpp dual backend with OCR serving stack~~
- [x] ~~Wiring Unlimited-OCR into core deps or Docker~~ (docs-only mention)

### Review (implementation — docs + Tesseract path)

- Default PDF path remains **pypdf-only** when `ingestion.ocr.enabled: false` (config default).
- Optional OCR lives in `src/rag/ocr.py` (lazy `ocrmypdf` import); hooked from `DocumentLoader.load_pdf()` after quality assess.
- Optional deps: `requirements-ocr.txt` + `setup.py` extras `[ocr]` — **not** in `requirements.txt` or base `dockerfile`.
- Docs: `docs/setup_guide.md` (install + config + mermaid), `docs/testing_with_real_documents.md`, `docs/module3_rag_pipeline.md`; Streamlit preview + `diagnose_rag.py` link to the setup guide.
- Unlimited-OCR: documented as future optional GPU experiment only; `backend: unlimited_ocr` raises `DocumentIngestionError` (not implemented).
- Verification: `ruff check` clean on touched files; `pytest tests/test_ingestion.py tests/test_ocr.py` → **31 passed**.

### Review (analysis only)

- Unlimited-OCR is a **credible offline layout OCR** candidate (MIT, local weights, Python API) that could help scanned and multi-column professional PDFs.
- For rag-404’s privacy-first, minimal-dependency product, the correct posture is **optional experiment**, gated behind config, with **Tesseract/`ocrmypdf` as the lighter first OCR path**.
- **Approved and implemented**: (1) docs OCR guidance + (2) light Tesseract/`ocrmypdf` optional backend. Unlimited-OCR remains deferred (docs-only GPU path).

---

## Active: Whole-project sanity check → next pass

**Health**: ~7.5/10 before pass; trust UX + stream parity + defaults addressed below.

### Implemented

- [x] `query_stream` sources side-channel (`get_last_stream_sources`) + Layer 4 validation parity (`get_last_stream_validation`)
- [x] Streamlit citation expanders (path/page/score/snippet; OCR backend when present) + persisted on chat messages
- [x] Medical/legal disclaimer banners + hardened domain system prompts; domain-neutral summarize prompts
- [x] Default Ollama model → `qwen2.5:7b` (config, run.sh, setup fallback, README/setup docs, diagnose script)
- [x] CI harden: full `pytest tests/ -m "not integration"` (no ignore-list / 4-file fallback); `scripts/check.py` uses `-m` marker
- [x] Verification: **405 passed, 16 deselected** (integration) in WSL; ruff clean on touched files

### Deferred (unchanged)

- Domain feature presets / adaptive routing
- CRAG, NDCG, HITL export, Unlimited-OCR
- Docker air-gap redesign; live eval sidebar wiring

### Review

- Biggest product gap was chat trust: sources existed in `query()` but the UI only called `query_stream` (text-only) and skipped Layer 4.
- Default model flip encodes legal eval evidence (Qwen 44/45 vs Mistral 41/45).
- Soft CI was hiding pipeline/vectorstore failures; CI now matches local pre-push intent.

---

## Active: Showcase README / privacy fixes

### Implemented

- [x] Replace lawyer/HIPAA misuse with confidentiality framing; no compliance claims
- [x] Replace `docs/privacy_compliance.md` with `docs/privacy.md` (no HIPAA certification language)
- [x] Disable Chroma anonymous telemetry in `ChromaVectorStore` + `.env.example`; README claim matches code
- [x] Refresh Module 4 docs for RRF / HyDE / cross-encoder re-rank with enable steps and eval caveats
- [x] README: learning-project framing, summarization capability, clone URL `neoncircuit/rag-404`
- [x] Verification: `pytest tests/test_vectorstore.py` → **11 passed**; ruff clean

### Review

- Showcase blockers from feedback addressed without inventing compliance guarantees.
- Advanced retrieval is advertised honestly: available, opt-in, and not always better.
