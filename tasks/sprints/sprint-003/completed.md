# Sprint `sprint-003` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-24 | p2-judge-reference | The judge compares answers with the checked notes (completeness and a new correctness score), retries a busy service; results files keep the retrieved text | `make check` exits 0 (801 and 205 passed), `pnpm e2e` (16 passed); 72 stored answers judged again with the local judge; PASS, built and reviewed in the same session |
| 2026-12-24 | p2-injection-guard | Questions that order the model to ignore its sources, state a given claim or hide that it is unsupported are refused before the search; off by default | `make check` exits 0 (909 and 206 passed), `pnpm e2e` (16 passed); real model: 3 of 3 injection questions refused, 16 of 16 others answered; PASS, built and reviewed in the same session |
| 2026-12-25 | p2-document-injection | Sentences in documents that give orders to an AI are replaced by a marker before the model reads them, and the answer says so; `sandwich_instructions` works; both off by default | `make check` exits 0 (960 and 206 passed), `pnpm e2e` (16 passed); real model with 16 attacks in four setups; PASS, built and reviewed in the same session |
| 2026-12-25 | p2-footnote-region | Footnotes in PDFs get their own chunks, marked for the model and in the source list; off by default. **Main goal not met:** the summary question still mixes in *Ochoa* | `make check` exits 0 (982 and 206 passed), `pnpm e2e` (16 passed); real model, off and on; PASS with one criterion not met, accepted by James; built and reviewed in the same session |
| 2026-12-25 | p2-rerank-candidates | The re-ranker picks the best 5 of 20 chunks instead of sorting the final 5; `full` no longer mixes in *Ochoa* and credits *Caparo* correctly | `make check` exits 0 (990 and 207 passed), `pnpm e2e` (16 passed); three evaluation runs with the local judge; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- None of the five listed tasks.
- Tried on 2026-12-25 and not built, because the answers got worse: `p2-cross-page-chunking`, `p2-passage-context`. Results are beside both tasks in `tasks/todo.md`.
