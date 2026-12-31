# Backlog

*Not in scope until the human pulls it into `current_sprint.md`. Agents don't work from this file.*

Showcase plan for AI engineering interviews: baseline → web app → measured fix → demo → deck. Each sprint below maps to one phase.

Slug prefixes name the phase, not the sprint: `p5-*` runs before `p2-*`.

## Sprint 002 — Web app

Closed 2026-12-24. See `sprints/sprint-002/sprint.md`.

## Sprint 003 — Candidate fixes, chosen by data

Closed 2026-12-25, goal partly met. See `sprints/sprint-003/sprint.md`.

## Left over from Sprint 003 — no sprint yet

Goal: `full` finds at least as many pages as `basic`, and per-domain defaults are justified by results JSON. The old 5→1 footnote failure did not reproduce (`docs/lessons.md`, Legal Baseline).

- [ ] `p2-medical-golden` — moved from sprint-001. James saves the three CDC PDFs in `data/samples/`; draft 15–20 rows, James verifies, then run the medical baseline (`basic`, `full`, three times). Brief: "Medical half" in `sprints/sprint-001/tasks/p1-golden-sets/task.md`. Must finish before `p2-fix-eval`, which needs both domains
- [ ] `p2-pdf-eval-fixtures` — add PDF-sourced golden items, including the SJLS footnote-adjacent case, plus one table PDF and one scanned-page PDF; update the eval runner to ingest PDFs and log results JSON
- [ ] `p2-pdf-normalise` — add a new `src/rag/pdf_text.py` module for repeated header/footer removal and line-end hyphen rejoining; config flag default off; tests cover both flag states, header removal, and `witnessed` rejoining
- [ ] `p2-cross-page-chunking` — add `page_start` / `page_end` metadata while preserving `page` and citation behavior; chunk continuous document text across page boundaries; verify `query()` / `query_stream()` parity. Trial on 2026-12-25, not built: joined as they are, `full` finds fewer pages, because footnotes and footers land mid-sentence. With both set aside first it finds more (analytical recall 0.61 → 0.82, or 0.68 counting only a passage's first page), but the answers get worse: the *Caparo* test is wrong in 3 of 3 runs, before 0 of 3, because the cuts moved and one now falls inside the test. Solve the short passages (about 500 characters) first, then try again and read the answers
- [ ] `p2-passage-context` — search with the short passages, but give the model the passage before and after each one too; setting off by default. Trial on 2026-12-25, not built: `basic` stops mixing another case into the ruling (3 of 3 runs, before 0 of 3), but 5 of 114 answers cite sources that do not exist, because the model copies footnote numbers. Naming the valid source numbers in the prompt does not fix that; `footnote_detection` does (0 of 114), but then `full` names *Ochoa* in the ruling in 2 of 3 runs. Three runs per question on one article, read by Claude
- [ ] `p2-docx-tables` — walk DOCX document structure in reading order and preserve table cells as pipe-delimited rows with `metadata["has_tables"]`; add a table fixture
- [ ] `p2-ocr-skip-text` — make `skip_text=True` the OCR default, keep `force_ocr` opt-in, and add a per-page quality report suitable for targeted OCR; assert injected OCR kwargs in tests
- [ ] `p2-test-store` — `tests/test_mlflow_pipeline_integration.py` opens the real vector store in `data/embeddings/chroma`; give the tests a temporary one, and prove it by comparing checksums before and after
- [ ] `p2-query-router` — `src/rag/query_router.py`, rules-based (no LLM call): exact-term signals → hybrid on/HyDE off; vague/analytical → HyDE on; per-domain presets in config; explicit `use_*` args override; `reason` logged to MLflow + shown in UI
- [ ] `p2-rerank-fusion` — `reranker.mode: replace | fuse` (RRF of cross-encoder rank with original retrieval rank) — targets footnote promotion directly. Trial on 2026-12-25: no gain with 5 candidates and little with 20 (`p2-rerank-candidates`), so measure again before building
- [ ] `p2-relevance-gate` — CRAG-lite: abstain when top evidence is below threshold, reusing cross-encoder score; no extra LLM call
- [ ] `p2-fix-eval` — run `basic`, `full`, `full+router`, `full+fuse`, `full+gate`, `full+normalise`, `full+footnote`, `full+cross-page`, `full+footnote+fuse`, best combo on both domains, including the PDF-sourced items from `p2-pdf-eval-fixtures` (footnote fix at ingestion vs at rerank); encode chosen defaults as presets; write findings to `docs/lessons.md`

## Sprint 004 — Interview demo

Closed 2026-12-27, all but the recording. See `sprints/sprint-004/sprint.md`.

## Sprint 005 — Document types

Closed 2026-12-28. See `sprints/sprint-005/sprint.md`.

## Sprint 006 — Recording and deck

Closed 2027-01-01, goal partly met. See `sprints/sprint-006/sprint.md`.

## Left over from Sprint 006 — for the next sprint

The folders of the two started tasks are in `sprints/sprint-006/tasks/`. Move them back to `active/` when the next sprint opens.

- [ ] `p3-readme-recording` — James uploads `data/outputs/demo/rag-404-demo.mp4` on GitHub and gives the link; then it goes near the top of `README.md`, review
- [ ] `p3-backup-recording` — James rehearses `docs/demo_script.md` once, timed and aloud, with Wi-Fi off in Windows for step 5, then records a full run as a fallback for the interview and for the CV. Afterwards remove "not made yet" from the script
- [ ] `p4-deck` — supports the live demo: problem · architecture · the 5→1 story · evaluation method · fix and results · security layers · trade-offs and non-goals · what is next. James decides the length (5-minute walkthrough or 30-minute deep dive)
- [ ] `p2-better-summaries` — measure without and with `--context` again, read all summaries, shorten `src/rag/summarizer.py`, review; then James decides about switching it on

## Deferred

Carried from `done/legacy-todo/todo.md`.

- Human-in-the-loop review: "flag for review" + export Q&A + sources JSONL (local audit trail)
- Optional local domain embeddings via config (clinical/legal Sentence Transformer)
- Expand medical eval corpus (antibiotic doc too thin for mechanism questions)
- Parent–child chunking for long guidelines
- Unlimited-OCR spike (GPU, optional) — out of scope per AGENTS.md rule 18 until proven
- Docker air-gap redesign; live eval sidebar wiring
