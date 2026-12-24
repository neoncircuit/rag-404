# Sprint `sprint-003` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-24 | p2-judge-reference | The judge compares answers with the checked notes (completeness and a new correctness score), retries a busy service; results files keep the retrieved text | `make check` exits 0 (801 and 205 passed), `pnpm e2e` (16 passed); 72 stored answers judged again with the local judge; PASS, built and reviewed in the same session |
| 2026-12-24 | p2-injection-guard | Questions that order the model to ignore its sources, state a given claim or hide that it is unsupported are refused before the search; off by default | `make check` exits 0 (909 and 206 passed), `pnpm e2e` (16 passed); real model: 3 of 3 injection questions refused, 16 of 16 others answered; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- None so far
