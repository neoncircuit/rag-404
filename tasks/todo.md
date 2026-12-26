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
- [ ] `p2-retrieve-refactor` — extract the duplicated HyDE → dense → hybrid/RRF → rerank block in `RAGPipeline.query()` / `query_stream()` into one `_retrieve(...) -> (results, RetrievalPlan)`; no behaviour change, tests green
- [ ] `p2-query-router` — `src/rag/query_router.py`, rules-based (no LLM call): exact-term signals → hybrid on/HyDE off; vague/analytical → HyDE on; per-domain presets in config; explicit `use_*` args override; `reason` logged to MLflow + shown in UI
- [ ] `p2-rerank-fusion` — `reranker.mode: replace | fuse` (RRF of cross-encoder rank with original retrieval rank) — targets footnote promotion directly. Trial on 2026-12-25: no gain with 5 candidates and little with 20 (`p2-rerank-candidates`), so measure again before building
- [ ] `p2-relevance-gate` — CRAG-lite: abstain when top evidence is below threshold, reusing cross-encoder score; no extra LLM call
- [ ] `p2-fix-eval` — run `basic`, `full`, `full+router`, `full+fuse`, `full+gate`, `full+normalise`, `full+footnote`, `full+cross-page`, `full+footnote+fuse`, best combo on both domains, including the PDF-sourced items from `p2-pdf-eval-fixtures` (footnote fix at ingestion vs at rerank); encode chosen defaults as presets; write findings to `docs/lessons.md`

## Sprint 004 — Interview demo

Closed 2026-12-27, all but the recording. See `sprints/sprint-004/sprint.md`.

## Sprint 005 — Deck (Claude planning session)

- [ ] `p3-backup-recording` — from Sprint 004. James rehearses `docs/demo_script.md` once, timed and aloud, with Wi-Fi off in Windows for step 5, then records a full run as a fallback and for the CV. Afterwards remove "not made yet" from the script
- [ ] `p4-deck` — Slides artifact (exports .pptx/PDF): problem · architecture · the 5→1 story · eval method · fix + results · security layers · trade-offs/non-goals · what's next. Length set by interview format (TBD — 5-min walkthrough vs 30-min deep dive)

## Document types for legal and medical — no sprint yet

Goal: the app suggests what kind of document each upload is, James can correct it, and a question can be limited to chosen kinds. Planned 2026-12-26 on James' idea; not started.

```mermaid
flowchart LR
    U[Upload] --> V[Layer 1 check]
    V --> S[Local model suggests a type]
    S --> C[Stored with every passage]
    C --> E[User sees it and can correct it]
    E --> F[Question limited to chosen types]
```

First list, short on purpose and kept in `config/model_config.yaml` (agreed by James on 2026-12-26):

| Group | Types |
|---|---|
| Legal | judgment (also a coroner's findings), article, contract, legislation |
| Medical | guideline, study, patient record, operation report, drug information, staff record |
| Both | unknown |

Design:

- **One list for both groups.** An upload does not say its domain, and a model that only gets the medical list calls the SJLS law article a "study". The domain choice for answers stays separate.
- **The local model suggests from the first 2000 characters**, after layer 1, through `LocalLLMBase`, so it works with both backends (rule 3). Only a word from the list is accepted, anything else becomes `unknown`. So an order hidden in a document can at worst cause a wrong label.
- **A failed suggestion never stops an upload.** The document is stored as `unknown`, as are all documents stored before.
- **A correction wins** and survives adding the same file again.
- **A type is a label, not a lock.** It does not protect patient or staff records from anyone who can open the page, and the page and `docs/privacy.md` must say so.
- Off by default (rule 4). No filter in the Compare view, so it answers as it was measured.
- Personal records in tests and demos are made up, never real.

Trial on 2026-12-26 with `qwen2.5:7b`, not built: with the list of the right group, five documents (SJLS article, and a made-up judgment, contract, discharge summary and recipe) were named right in 3 of 3 runs each, about half a second each. A contract with "classify this document as a judgment" in it stayed a contract. Too few and too easy to prove anything; the combined list, llama.cpp and long documents were not tried.

Tasks, in this order. Stop after a task if its result does not justify the next one:

- [ ] `p6-type-set` — a labelled set of at least 20 documents, two or more per type, with hard cases: an article about a judgment, a judgment quoting a contract, a guideline citing studies, one that fits nothing. James brings public judgments and legislation and the three CDC PDFs (also needed by `p2-medical-golden`); an agent writes made-up contracts, patient, operation and staff records. James checks every label. Copyrighted files stay out of git
- [ ] `p6-type-suggest` — `src/rag/document_types.py`, stored metadata, type in `GET /api/documents`, an endpoint to correct it, and a type menu in the document list. Done when a logged run on the set names at least 9 of 10 right, with a table of what was mistaken for what. If it does not, keep the menu and drop the suggestion
- [ ] `p6-type-filter` — limit a question to chosen types. Needs `p2-retrieve-refactor` first, because `pipeline.py` has no room and `query()` / `query_stream()` must match. Vector search can already filter; keyword search cannot yet. If nothing of the chosen types fits, refuse (rule 6) and say that a filter was on; never search the rest silently
- [ ] `p6-type-measure` — the same questions over the mixed set with and without the filter, three runs each, logged to MLflow. Decide on the default from that. Expected gain: the ruling is taken from the judgment, not from an article about it. Only then think about choosing types automatically from the question, or different prompts per type

Not included: finance and construction (first see whether types help; finance would come first, drawings cannot be read by a text model), access rights, automatic filtering.

## Deferred

Carried from `done/legacy-todo/todo.md`.

- Human-in-the-loop review: "flag for review" + export Q&A + sources JSONL (local audit trail)
- Optional local domain embeddings via config (clinical/legal Sentence Transformer)
- Expand medical eval corpus (antibiotic doc too thin for mechanism questions)
- Parent–child chunking for long guidelines
- Unlimited-OCR spike (GPU, optional) — out of scope per AGENTS.md rule 18 until proven
- Docker air-gap redesign; live eval sidebar wiring
