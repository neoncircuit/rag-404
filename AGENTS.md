# AGENTS.md — rules for coding agents

Read `README.md` (scope) and `docs/architecture.md` (technical) before any task. Then `tasks/index.md` and `tasks/current_sprint.md`. Work only on the tasks listed there. If the sprint is `IDLE`, ask — never pull from the backlog.

**What this is**: a privacy-first, fully offline RAG system for professionals (lawyers, doctors) who cannot send confidential documents to cloud AI providers. A learning project — no compliance certification is claimed (`docs/privacy.md`).

## Hard rules

### Invariants — project-specific
1. **Offline at runtime.** After models are downloaded, core RAG (ingest, query, summarize) makes no network calls. Cloud LLM judges exist only for evaluation, are opt-in and default off.
2. **No cloud inference.** No OpenAI, Anthropic, Cohere or any hosted LLM/embedding/vector service in the RAG path. No LangChain, no LlamaIndex — built from scratch.
3. **Dual backend always.** Every LLM feature works with both `OllamaClient` and `LlamaCppClient` through `LocalLLMBase`. App code gets clients only from `create_client()` in `src/llm/utils.py`.
4. **Config-driven, default off.** Behaviour lives in `config/model_config.yaml` / `config/prompt_templates.yaml`, not hardcoded. New retrieval/generation features ship disabled, with tests for both enabled and disabled states.
5. **Security layers on every path.** All content passes the 4 layers (ingest validation → retrieval filter → context assembly → output validation). `query()` and `query_stream()` must stay at parity — a change to one needs a test proving the other matches.
6. **Fail closed on weak evidence.** Below the confidence threshold the system refuses; it never answers from empty or irrelevant context.
7. **Numbers come from runs.** Model/retrieval performance claims in docs or slides must trace to an MLflow-logged eval run (results JSON under `data/outputs/eval/`). No hand-typed scores.
8. **Optional extras stay optional.** OCR and cloud-judge dependencies never enter `requirements.txt` defaults or the base Docker image.

### Process
9.  Type hints + docstrings (Python); strict mode + JSDoc on exports (TS). No `Any`/`any` without a why-comment.
10. Tests never need network or a real LLM. Use fakes.
11. No new dependencies beyond Allowed dependencies without justification in handoff.md.
12. Not covered by the docs? Don't guess. Most conservative option, `TODO(question): …` marker, log the question in `docs/architecture.md` → Open questions.
13. One task per TODO item. Files under ~200 lines (generated files exempt). The legacy file already over (`src/rag/pipeline.py`) must not grow — extract instead.
14. The human commits. An agent commits only when the human invokes `/commit` after a reviewer `PASS`.
15. Never read, print, or commit `.env` or real secrets. `.env.example` only.
16. Layout, Commands and Env are updated in the same diff that changes them.
17. Permanent lessons go to `docs/` (`docs/lessons.md`), never left in task notes.
18. Out of scope: Unlimited-OCR / any GPU OCR backend, vLLM/SGLang in the stack, hosted vector DBs, any UI other than the Next.js app in `apps/`, cloud deploy as the default story.

### Project conventions
- **Code**: docstring description on a new line after `"""`, then `Args:` / `Returns:`. Absolute imports from root (`from src.rag.chunker import TextChunker`), no relative imports. stdlib → third-party → local. Raise custom exceptions from `src/handlers/error_handler.py`, never bare `Exception`; chain with `raise ... from err`.
- **Web app**: TypeScript strict, pnpm only, the API package `api/` imports from `src/` and never the other way round. The API listens on `127.0.0.1` only (inside Docker the published port is limited to it instead). No request from the page or its build may load fonts, scripts or images from another host.
- **Docs**: every terminal command in its own fenced block with a label line before it (copy-pastable). Every doc has at least one flow diagram (mermaid preferred).
- **Environment**: the virtualenv is `apps/backend-py/.venv`, auto-activated on entering the repo in WSL (direnv `.envrc`). `scripts/setup.py` must take a fresh clone to runnable.
- **CI**: run `make check` until clean before any push; it mirrors GitHub Actions.
- **Structure**: the repo root is the boundary — never reference or navigate above it. New Python code goes in an existing `src/` module, or in `api/` for the web API; page code goes in `apps/frontend-ts/`. Open data and model files through `config.resolve_path()`, never relative to the current folder; no new top-level directories without asking.
- **Principles**: simplest change that works; find root causes, no temporary fixes; touch only what the task needs. For non-trivial changes, ask whether there is a more elegant way before handing off — but don't over-engineer obvious fixes. Failing tests or CI inside your task's scope: fix them without asking; outside scope: note in handoff.md.

## Roles (tool-agnostic)

Pipeline: **planner → coder → reviewer → human commits**. Any tool may fill any role; the files are the interface. One session holds one role at a time — state it at the top of your first message.

| Role | Does | Writes | Never |
|---|---|---|---|
| Planner | Picks next item; approach, steps, files in scope, checkable acceptance criteria | `tasks/active/<slug>/task.md` | Writes code |
| Coder | Implements task.md exactly; records what changed and how to verify | `notes.md`, `handoff.md`, code + tests | Commits, or changes scope (→ stop, note in handoff.md, return to planner) |
| Reviewer | Checks diff against criteria and every handoff claim; runs `make check` | findings → `review.md` (persisted by main agent) | Fixes code |
| Human | Reads verdict, commits on PASS, archives folder, ticks TODO | git history | — |

**Verdicts:** `PASS` · `CHANGES REQUESTED` (numbered findings, each tied to a criterion or hard rule number) · `BLOCKED` (needs a decision; question logged in `docs/architecture.md` → Open questions).

**Task folder:** `tasks/active/<slug>/` → `task.md` · `notes.md` · `handoff.md` · `review.md`; archived to `tasks/sprints/sprint-NNN/tasks/<slug>/` inside a sprint, else `tasks/done/<slug>/`.

**Rules across roles**
- Acceptance criteria checkable by a command or by reading a specific file — no "works well".
- Reviewer treats handoff.md as claims to verify, not facts. Anything under "not run" is residual risk in the verdict.
- Hard rules apply to every role.

## Allowed dependencies
- **Runtime** (`requirements.txt`): `ollama`, `llama-cpp-python`, `sentence-transformers`, `chromadb`, `rank-bm25`, `pypdf`, `python-docx`, `pyyaml`, `psutil`, `numpy`, `mlflow`.
- **Eval-only, optional**: `google-genai`, `anthropic` (judge backends; lazy-imported).
- **Optional extras**: `ocrmypdf` (`requirements-ocr.txt`, + Tesseract binary).
- **Web API runtime** (added to `requirements.txt` by `p5-api-chat`; already installed through other packages): `fastapi`, `uvicorn`. `python-multipart` is not used: uploads send the file as the raw body with `X-Filename`.
- **Frontend** (`apps/frontend-ts/package.json` with a committed `pnpm-lock.yaml`): `next`, `react`, `react-dom`. Dev only: `typescript`, `@types/*`, `tailwindcss`, `@tailwindcss/postcss`, `eslint`, `eslint-config-next`, `vitest`, `jsdom`, `@testing-library/react`, `@playwright/test`. No component library, state library or HTTP client.
- **Dev/test**: `pytest`, `pytest-cov`, `ruff`; notebooks: `jupyter`, `ipywidgets`, `matplotlib`, `seaborn`.
- **Forbidden**: LangChain, LlamaIndex, OpenAI SDK, Pinecone/Weaviate/any hosted vector DB, any runtime cloud inference client.

## Layout
In this file and in `docs/`, `src/`, `config/`, `scripts/`, `tests/`, `examples/`, `notebooks/`, `api/` and `requirements*.txt` mean the folders and files in `apps/backend-py/`. `data/`, `models/` and `.env` are in the repo root.

```
apps/             web app, built during sprint-002 (contract: docs/web_api.md)
  backend-py/     the Python project with its own .venv; also has examples/ and notebooks/
    api/          FastAPI layer over RAGPipeline; no RAG logic
    src/ config/ scripts/ tests/   listed below
  frontend-ts/    Next.js + TypeScript page, built to static files the API serves; scripts/ holds dev/build helpers
src/
  llm/            LLM backends behind LocalLLMBase (Ollama, llama.cpp) + embedding client; create_client() factory;
                  usage.py (tokens read and written for one answer)
  rag/            pipeline.py orchestrates ingest/query/summarize; chunker, retriever, vectorstore (Chroma),
                  passage_search (the search step of both answer paths), bm25_retriever (hybrid/RRF), reranker, hyde, query_rewriter,
                  chat_history (how much of a long chat fits in the prompt), ocr (optional),
                  document_types (suggested or corrected label of a document), document_marks (keeps documents apart in the prompt),
                  document_names (finds the court cases that a question names), summary_steps (partial summaries and combining them), summary_facts (fact sheet for the steps of a summary),
                  document_overview (who, what and when of a document, written once and given to every question),
                  citation_check (leaves out citations that the model made up in an overview or a fact sheet);
                  security layers: content_validator, input_sanitizer, retrieval_filter, context_assembler, output_validator
  eval/           judge backends (JudgeBase: ollama, gemini, anthropic) + retrieval/refusal metrics + judge retry
  prompt_engineering/  templates, few-shot, chaining
  quantization/   quantization fundamentals + benchmarks (learning module 1)
  utils/          logger, SQLite cache, MLflow client (degrades gracefully), security audit logger, token counter
  handlers/       custom exceptions — the only exceptions code may raise
config/           model_config.yaml (backends, features, security, MLflow) · prompt_templates.yaml · logging_config.yaml
scripts/          setup, repair_deps.py (dependency check + repair, used by run.sh), model/test-doc download, check.py (CI mirror), diagnose_rag, domain eval scripts, eval_document_types.py (suggested types), eval_mixups.py (answers that mix up documents, filter by type, questions that name a case), eval_summaries.py (facts that summaries miss or get wrong), eval_overviews.py (first questions about a document), prepare_demo.py (used by run.sh --demo; its steps are in demo_steps.py, local_app.py calls the running app)
docs/             learning modules 1–5, architecture, privacy, setup, demo_script.md, demo_questions.md (what may be asked during the demo), deck/index.html (slides for before the demo) with deck_notes.md (what to say, source of every number), lessons.md (permanent lessons)
tests/            pytest, mirrors src/; @pytest.mark.integration = needs live Ollama (skipped in CI)
data/             runtime data — gitignored except committed eval sets
models/           GGUF + cached embedding models — gitignored
tasks/            sprint system — see tasks/index.md
```

## Commands (keep working, from the repo root unless the label names a folder)
Set up a fresh clone (creates `.venv`, installs deps, copies `.env`):
```bash
python apps/backend-py/scripts/setup.py
```
Launch the finished web app on `http://127.0.0.1:8404` (repairs missing, outdated or corrupted dependencies, starts Ollama, pulls default model, builds the page if it changed; Node 24 and pnpm are needed to build or repair the page):
```bash
./run.sh
```
The same, then get it ready to show: sample article in its own `demo` collection and a copy for the Compare view, models loaded and kept, one question answered (needs `data/samples/1487-1994-sjls-jul-171.pdf`; `make demo` does the same). Wait for "Demo ready":
```bash
./run.sh --demo
```
Start the API on 8404 and the live page on `http://127.0.0.1:8405` with reload (same environment checks; always needs Node 24 and pnpm); `make dev` and `pnpm dev` (run inside `apps/frontend-ts/`) do the same:
```bash
./run.sh --dev
```
Validate and repair the environment without launching (also checks frontend packages, does not build):
```bash
./run.sh --check
```
Python format + lint + unit tests only, same as CI — exit 0 means push-ready:
```bash
python apps/backend-py/scripts/check.py
```
Python and frontend lint, typecheck, unit tests and static build, same as CI:
```bash
make check
```
Unit tests only for Python and frontend (no Ollama needed):
```bash
make test
```
Unit tests only (no Ollama needed) (run inside `apps/backend-py/`):
```bash
pytest tests/ -m "not integration"
```
Frontend lint (run inside `apps/frontend-ts/`):
```bash
pnpm lint
```
Frontend typecheck (run inside `apps/frontend-ts/`):
```bash
pnpm typecheck
```
Frontend unit tests (run inside `apps/frontend-ts/`):
```bash
pnpm test
```
Frontend static build (run inside `apps/frontend-ts/`):
```bash
pnpm build
```
Install the browser for the browser tests, once (run inside `apps/frontend-ts/`):
```bash
pnpm exec playwright install --only-shell chromium
```
Browser tests on the built page, with a fake pipeline (run inside `apps/frontend-ts/`, after `pnpm build`):
```bash
PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e
```
Write the slides as a PDF to `data/outputs/deck/` (run inside `apps/frontend-ts/`, after the browser is installed):
```bash
node scripts/deck-pdf.mjs
```
Integration tests (needs `ollama serve` and the default model) (run inside `apps/backend-py/`):
```bash
pytest tests/ -m integration
```
Domain evaluation (needs Ollama; judge config in `config/model_config.yaml`) (run inside `apps/backend-py/`):
```bash
python scripts/run_eval.py --domain legal --configs basic,full
```
Measure the suggested document types (needs Ollama and the real documents in `data/samples/`) (run inside `apps/backend-py/`):
```bash
python scripts/eval_document_types.py
```
Count answers that mix up documents (needs Ollama and the real documents in `data/samples/`; without `--marks` for the comparison) (run inside `apps/backend-py/`):
```bash
python scripts/eval_mixups.py --marks
```
Measure the filter by document type (same needs; without `--filter` for the comparison) (run inside `apps/backend-py/`):
```bash
python scripts/eval_mixups.py --set types --marks --filter
```
Measure questions that name a court case (same needs; without `--named` for the comparison) (run inside `apps/backend-py/`):
```bash
python scripts/eval_mixups.py --set names --use confirm --marks --named
```
Count facts that summaries miss or get wrong (same needs, about an hour; without `--context` for the comparison; run it again after an interruption and it continues) (run inside `apps/backend-py/`):
```bash
python scripts/eval_summaries.py --context
```
Count right answers to first questions about a document (same needs, about 10 minutes; without `--overview` for the comparison; run it again after an interruption and it continues) (run inside `apps/backend-py/`):
```bash
python scripts/eval_overviews.py --overview
```
Start the web app on `http://127.0.0.1:8404` (after `pnpm build`; restart it after every build, because the page's script hashes are read at the start) (run inside `apps/backend-py/`):
```bash
python -m api
```

## Gitignored assets (rebuilt, not in git)
- `models/*.gguf`, `models/embeddings/`, `models/reranker/` — `ollama pull <model>` or `scripts/download_models.py`; embeddings and reranker download on first use
- `data/embeddings/` — rebuilt by re-ingesting documents
- `data/cache/*.db` — rebuilt on first use
- `.env` — copied from `.env.example` by `scripts/setup.py`

## Env (`.env.example`)
- `MODELS_DIR=models/`, `DATA_DIR=data/`, `LOG_LEVEL=INFO`, `WEB_PORT=8404`
- `ANONYMIZED_TELEMETRY=False` — Chroma telemetry off (also enforced in code)
- `OLLAMA_HOST=http://localhost:11434`, `OLLAMA_NUM_GPU=99` (force GPU layers in WSL2)
- Docker Compose publishes the web app on `127.0.0.1:${WEB_PORT:-8404}` and sets `OLLAMA_HOST=http://host.docker.internal:11434` for the container (overrides the root `.env` value)
- `MLFLOW_TRACKING_URI=http://localhost:5000` — shared MLflow container; overrides config
- `REFUSE_INJECTION` — not set by default; `true` or `false` overrides `security.query.refuse_injection`, where the switch on the page starts. `./run.sh --demo` sets it to `true` for that start
- `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` — eval judges only, optional, never needed for core RAG
