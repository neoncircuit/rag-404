# Backlog

*Not in scope until the human pulls it into `current_sprint.md`. Agents don't work from this file.*

Showcase plan: measured fix → demo → deck for job interviews. Each sprint below maps to one phase.

## Sprint 002 — Candidate fixes, chosen by data

Goal: the 5→1 footnote failure is fixed without any category regressing, and per-domain defaults are justified by results JSON.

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

## Sprint 003 — Interview demo

Goal: cold boot → demo-ready in one command; a ~5-minute run of show that never depends on luck.

- [ ] `p3-prepare-demo` — `scripts/prepare_demo.py`: ingest the legal sample article into a `demo` collection, warm Ollama + embedding + reranker models
- [ ] `p3-compare-mode` — Streamlit Compare mode: one question, two configs side by side (answer, sources with page + score, route reason, latency); new module, don't grow `components.py`
- [ ] `p3-demo-script` — `docs/demo_script.md` (mermaid): factual + citations → out-of-scope refusal → injection blocked (audit log) → Compare mode on the footnote query → Wi-Fi off, still answers
- [ ] `p3-backup-recording` — James records a full run as fallback

## Sprint 004 — Deck (Claude planning session)

- [ ] `p4-deck` — Slides artifact (exports .pptx/PDF): problem · architecture · the 5→1 story · eval method · fix + results · security layers · trade-offs/non-goals · what's next. Length set by interview format (TBD — 5-min walkthrough vs 30-min deep dive)

## Deferred

Carried from `done/legacy-todo/todo.md`.

- Human-in-the-loop review: "flag for review" + export Q&A + sources JSONL (local audit trail)
- Optional local domain embeddings via config (clinical/legal Sentence Transformer)
- Expand medical eval corpus (antibiotic doc too thin for mechanism questions)
- Parent–child chunking for long guidelines
- Unlimited-OCR spike (GPU, optional) — out of scope per AGENTS.md rule 18 until proven
- Docker air-gap redesign; live eval sidebar wiring
- Split into `apps/frontend/` and `apps/backend/` (James's proposal, 2026-12-22) — only if a second frontend (e.g. React) or a separately run backend is wanted; revisit after the baseline. Give it its own sprint: a localhost-only API that keeps all four security layers first, then the folder move (~90 Python files plus Docker, `run.sh`, docs). Python package folders cannot contain hyphens. Needs AGENTS.md rule 18 (no UI rewrite) and Layout changed first
