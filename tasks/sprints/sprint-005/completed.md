# Sprint `sprint-005` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-27 | p5-web-chats | Chat dashboard: several chats in a sidebar, each with its own collection; documents and settings in a side panel | `make check` exits 0 (1116 and 238 passed), `pnpm e2e` (22 passed); all demo steps walked once with `qwen2.5:7b`; PASS, built and reviewed in the same session |
| 2026-12-27 | p6-type-set | 36 labelled documents for ten types and `unknown`, 10 of them real, with a test that checks the set | `make check` exits 0 (1125 and 238 passed); James confirmed all 36 types from a list; PASS, built and reviewed in the same session |
| 2026-12-28 | p6-type-suggest | Type menu for each stored document, and a suggestion by the local model (off by default) | 24 of 26 right in three runs (MLflow `e25f4b51fecc4fef8394d9e1d41d4fc2`), but both articles called judgments; `make check` and 23 browser tests exit 0; llama.cpp not tried; PASS, built and reviewed in the same session |
| 2026-12-28 | p6-type-articles | One sentence in the prompt tells an article from the judgment it discusses; eight more labelled documents | 30 of 30 right, before 28 (MLflow `dade0f5897df4358851299a52a2104d1`, `56750f0ef5244f1996f86380ed851a43`); evidence thin, see `docs/evaluation.md`; `make check` exits 0; James confirmed the labels; PASS, built and reviewed in the same session |
| 2026-12-28 | p2-retrieve-refactor | `query()` and `query_stream()` share one search step in `src/rag/passage_search.py`; `pipeline.py` 726 to 670 lines | 256 recorded answers identical before and after; `make check` exits 0 (1184 and 246 passed); llama.cpp not run; PASS, built and reviewed in the same session |
| 2026-12-28 | p6-type-filter | A question can be limited to chosen document types, in both searches and both answer paths; a refusal names the filter | `make check` exits 0 (1222 and 256 passed), 24 browser tests, 10 questions with the real model; an answer mixed two judgments with and without the filter, not fixed; PASS, built and reviewed in the same session |
| 2026-12-28 | p2-document-marks | Each passage names the first words of its document, on by default; mixed-up answers 12 to 0 of 99 (basic) and 16 to 3 of 99 (full) | `make check` exits 0 (1242 and 256 passed), four measured runs in MLflow; one question is still mixed up in the full setup; counted by hand, not blind; PASS, built and reviewed in the same session |
| 2026-12-28 | p6-type-measure | Filter by type measured on 32 questions; no type is chosen by default | Right document found 26 instead of 22 of 27 (basic) and 27 instead of 24 (full), but 0 of 5 answers in another type; four runs in MLflow; `make check` exits 0 (1245 and 256 passed); PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- `p2-sentence-cuts`: built and measured on 2026-12-27, then taken out (James). It repaired some answers and broke others, see `docs/lessons.md`. Not carried over
