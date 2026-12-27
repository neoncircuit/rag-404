# Sprint `sprint-005` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-27 | p5-web-chats | Chat dashboard: several chats in a sidebar, each with its own collection; documents and settings in a side panel | `make check` exits 0 (1116 and 238 passed), `pnpm e2e` (22 passed); all demo steps walked once with `qwen2.5:7b`; PASS, built and reviewed in the same session |
| 2026-12-27 | p6-type-set | 36 labelled documents for ten types and `unknown`, 10 of them real, with a test that checks the set | `make check` exits 0 (1125 and 238 passed); James confirmed all 36 types from a list; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- `p2-sentence-cuts`: built and measured on 2026-12-27, then taken out (James). It repaired some answers and broke others, see `docs/lessons.md`. Not carried over
