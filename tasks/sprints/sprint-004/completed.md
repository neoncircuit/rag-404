# Sprint `sprint-004` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-25 | p3-prepare-demo | `./run.sh --demo` starts the app, opens a separate `demo` collection with the sample article, loads the models and keeps them loaded | `make check` exits 0 (1010 and 207 passed), `pnpm e2e` (16 passed); real launcher with `qwen2.5:7b` on a temporary store; PASS, built and reviewed in the same session |
| 2026-12-25 | p3-demo-script | `docs/demo_script.md`: five tested steps for about 5 minutes; `./run.sh --demo` also switches the question guard on | `make check` exits 0 (1017 and 207 passed); 10 of 10 chats right with `qwen2.5:7b`, browser walk, one run without network; PASS, written and reviewed in the same session |
| 2026-12-25 | p2-source-name | The model no longer reads file paths or names, so answers cannot repeat them; also a demo test that failed on Windows in CI | `make check` exits 0 (1020 and 207 passed); 57 checked answers before and after with `qwen2.5:7b`, 0 of 214 trial answers with a path; PASS, written and reviewed in the same session |
| 2026-12-26 | p3-compare-mode | Compare view: one question answered by `basic` and `full` side by side, offered while the demo collection is open; new step 5 in the demo script | `make check` exits 0 (1039 and 215 passed), `pnpm e2e` (17 passed); 60 of 60 counted answers right with `qwen2.5:7b`, 20 of them without network; PASS, built and reviewed in the same session |
| 2026-12-26 | p3-guard-switch | "Block suspicious questions" switch beside Send, in Chat and Compare; demo step 3 shows an order obeyed, then refused | `make check` exits 0 (1058 and 220 passed), `pnpm e2e` (18 passed); 20 of 20 demo chats as described with `qwen2.5:7b`; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- `p3-backup-recording`: only James can record it. Moved to Sprint 006 in `tasks/todo.md`, with a timed rehearsal first
