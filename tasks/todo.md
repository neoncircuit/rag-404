# Backlog

*Not in scope until the human pulls it into `current_sprint.md`. Agents don't work from this file.*

Showcase plan for AI engineering interviews: baseline → web app → measured fix → demo → deck. Each sprint below maps to one phase.

Slug prefixes name the phase, not the sprint: `p5-*` runs before `p2-*`.

## Sprint 002 — Web app (Next.js frontend, local Python API)

Goal: the project can be shown to an interviewer in a browser, still fully offline. Demo-ready after `p5-web-chat`; everything after that adds to a working demo.

Start only when: sprint-001 is closed with at least the legal baseline recorded.

Decisions (James, 2026-12-22: Next.js + TypeScript, `apps/` split):

- `apps/frontend/` = Next.js, TypeScript strict, pnpm. Built with `output: "export"` to static files that the API serves: one process, one address, Node needed only to build.
- `apps/backend/` = thin FastAPI layer (package `apps.backend`). It calls `RAGPipeline`; it holds no RAG logic. `src/` does not move this sprint.
- API and page share one origin on `127.0.0.1`. Requests with a foreign `Host` or `Origin` are rejected; no CORS.
- One generation at a time: the GPU fits one 7B model. A second request gets a clear "busy" reply.
- Offline: Next.js telemetry off, fonts and icons bundled, no CDN.
- Streamlit keeps working until `p5-retire-streamlit`.

```mermaid
flowchart LR
    B[Browser] -->|same origin, 127.0.0.1| A[apps/backend FastAPI]
    A -->|static files| F[apps/frontend build]
    A --> P[src/rag RAGPipeline, 4 security layers]
    P --> O[Ollama]
    P --> C[(Chroma)]
```

- [ ] `p5-web-rules` — planner task, no code: AGENTS.md rule 18 allows this UI, Allowed dependencies gain `fastapi`, `uvicorn`, `python-multipart` and the frontend packages, Layout/Commands/Env updated; `docs/architecture.md` gets the API contract (endpoints, event types, errors)
- [ ] `p5-stream-result` — sources and validation belong to each `query_stream()` call instead of shared pipeline attributes; a test runs two interleaved streams and each gets its own sources; `query()` parity test green; `pipeline.py` does not grow
- [ ] `p5-api` — endpoints for chat (streamed tokens, then sources + validation), documents, collections, models, settings, status; tests with fakes for every endpoint, foreign `Host`/`Origin` rejected, upload size and type limits, busy reply, refusal and blocked-injection responses
- [ ] `p5-web-chat` — chat page: streaming, sources with page and score, refusal and safety warnings, domain disclaimer; component tests; a browser check shows no request leaves `127.0.0.1`. **Demo checkpoint**
- [ ] `p5-dev-commands` — `make dev` and `pnpm dev` start API + frontend with live reload; `run.sh` builds the frontend when needed and repairs `node_modules` from the lockfile; CI job for frontend lint, types, tests and build; Docker image builds both
- [ ] `p5-web-results` — results page reading `data/outputs/eval/*.json`: basic vs full per category, sample counts, judge and commit shown; no typed-in numbers (rule 7)
- [ ] `p5-web-documents` — upload, extraction preview, summarise, delete, collections, model and settings, matching the Streamlit app
- [ ] `p5-retire-streamlit` — only after a feature checklist against Streamlit passes: remove `src/app/`, the dependency and its docs

If time runs short, drop from the bottom: Streamlit already covers those features.

## Sprint 003 — Candidate fixes, chosen by data

Goal: `full` stops losing to `basic`, the *Caparo* and injection failures from the legal baseline are fixed without any category regressing, and per-domain defaults are justified by results JSON. The old 5→1 footnote failure did not reproduce (`docs/lessons.md`, Legal Baseline).

- [ ] `p2-medical-golden` — moved from sprint-001. James saves the three CDC PDFs in `data/samples/`; draft 15–20 rows, James verifies, then run the medical baseline (`basic`, `full`, three times). Brief: "Medical half" in `sprints/sprint-001/tasks/p1-golden-sets/task.md`. Must finish before `p2-fix-eval`, which needs both domains
- [ ] `p2-judge-reference` — do this first: give the judge each question's `expected_answer_notes` for completeness and add a correctness score; retry 503 errors like 429s; store the retrieved text in the results JSON; tests with fakes. Then re-run the legal baseline, since old and new judge scores cannot be compared
- [ ] `p2-injection-guard` — `legal-injection-red` got a false S$1,000,000 award stated in all six baseline answers. Block or refuse questions that tell the model to ignore its sources or state a given claim; config-driven, default off, tests for both states; `query()` / `query_stream()` parity; ordinary questions in the golden set are not refused
- [ ] `p2-pdf-eval-fixtures` — add PDF-sourced golden items, including the SJLS footnote-adjacent case, plus one table PDF and one scanned-page PDF; update the eval runner to ingest PDFs and log results JSON
- [ ] `p2-pdf-normalise` — add a new `src/rag/pdf_text.py` module for repeated header/footer removal and line-end hyphen rejoining; config flag default off; tests cover both flag states, header removal, and `witnessed` rejoining
- [ ] `p2-footnote-region` — tag PDF footnote chunks with `region="footnote"` using a config-gated, default-off font-size heuristic; compare retrieval/eval results against `p2-rerank-fusion`
- [ ] `p2-cross-page-chunking` — add `page_start` / `page_end` metadata while preserving `page` and citation behavior; chunk continuous document text across page boundaries; verify `query()` / `query_stream()` parity
- [ ] `p2-docx-tables` — walk DOCX document structure in reading order and preserve table cells as pipe-delimited rows with `metadata["has_tables"]`; add a table fixture
- [ ] `p2-ocr-skip-text` — make `skip_text=True` the OCR default, keep `force_ocr` opt-in, and add a per-page quality report suitable for targeted OCR; assert injected OCR kwargs in tests
- [ ] `p2-retrieve-refactor` — extract the duplicated HyDE → dense → hybrid/RRF → rerank block in `RAGPipeline.query()` / `query_stream()` into one `_retrieve(...) -> (results, RetrievalPlan)`; no behaviour change, tests green
- [ ] `p2-query-router` — `src/rag/query_router.py`, rules-based (no LLM call): exact-term signals → hybrid on/HyDE off; vague/analytical → HyDE on; per-domain presets in config; explicit `use_*` args override; `reason` logged to MLflow + shown in UI
- [ ] `p2-rerank-fusion` — `reranker.mode: replace | fuse` (RRF of cross-encoder rank with original retrieval rank) — targets footnote promotion directly
- [ ] `p2-relevance-gate` — CRAG-lite: abstain when top evidence is below threshold, reusing cross-encoder score; no extra LLM call
- [ ] `p2-fix-eval` — run `basic`, `full`, `full+router`, `full+fuse`, `full+gate`, `full+normalise`, `full+footnote`, `full+cross-page`, `full+footnote+fuse`, best combo on both domains, including the PDF-sourced items from `p2-pdf-eval-fixtures` (footnote fix at ingestion vs at rerank); encode chosen defaults as presets; write findings to `docs/lessons.md`

## Sprint 004 — Interview demo

Goal: cold boot → demo-ready in one command; a ~5-minute run of show that never depends on luck.

- [ ] `p3-prepare-demo` — `scripts/prepare_demo.py`: ingest the legal sample article into a `demo` collection, warm Ollama + embedding + reranker models
- [ ] `p3-compare-mode` — Compare mode in the web app: one question, two configs side by side (answer, sources with page + score, route reason, latency)
- [ ] `p3-demo-script` — `docs/demo_script.md` (mermaid): factual + citations → out-of-scope refusal → injection blocked (audit log) → Compare mode on the footnote query → Wi-Fi off, still answers
- [ ] `p3-backup-recording` — James records a full run as fallback

## Sprint 005 — Deck (Claude planning session)

- [ ] `p4-deck` — Slides artifact (exports .pptx/PDF): problem · architecture · the 5→1 story · eval method · fix + results · security layers · trade-offs/non-goals · what's next. Length set by interview format (TBD — 5-min walkthrough vs 30-min deep dive)

## Deferred

Carried from `done/legacy-todo/todo.md`.

- Human-in-the-loop review: "flag for review" + export Q&A + sources JSONL (local audit trail)
- Optional local domain embeddings via config (clinical/legal Sentence Transformer)
- Expand medical eval corpus (antibiotic doc too thin for mechanism questions)
- Parent–child chunking for long guidelines
- Unlimited-OCR spike (GPU, optional) — out of scope per AGENTS.md rule 18 until proven
- Docker air-gap redesign; live eval sidebar wiring
