# Current Sprint: `sprint-002`

**Sprint:** `sprint-002`
**Status:** `ACTIVE`
**Dates:** 2026-12-22 → not set
**Goal:** The project can be shown to an interviewer in a browser, still fully offline.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

- [x] Web app rules and API contract (`sprints/sprint-002/tasks/p5-web-rules/`)
- [x] Per-call stream results (`sprints/sprint-002/tasks/p5-stream-result/`)
- [x] Stop false safety warnings on short questions (`sprints/sprint-002/tasks/p5-output-check/`)
- [x] Local API: chat and status (`sprints/sprint-002/tasks/p5-api-chat/`)
- [x] Page setup and answer stream reader (`sprints/sprint-002/tasks/p5-web-base/`)
- [x] Chat screen (`sprints/sprint-002/tasks/p5-web-chat/`)
- [x] Serve the page (`sprints/sprint-002/tasks/p5-web-serve/`) **Demo checkpoint**
- [x] Keep chatting after a refused question (`sprints/sprint-002/tasks/p5-refusal-history/`)
- [x] Move the Python code to apps/backend-py (`sprints/sprint-002/tasks/p5-backend-move/`)
- [x] Start, build and ship the web app with one command (`sprints/sprint-002/tasks/p5-dev-commands/`)
- [x] Night shift look, with five colour schemes in light and dark (`sprints/sprint-002/tasks/p5-web-theme/`)
- [x] Add, preview, list and delete documents through the API (`sprints/sprint-002/tasks/p5-api-documents/`)
- [ ] Add, preview, list and delete documents in the page (`active/p5-web-documents/`). Starts after `p5-api-documents` is committed. From here Streamlit is no longer needed to use the project

Next, in this order. A task has no folder until the planner creates it with `new-task.sh`; the planner then replaces its line here.

- [ ] `p5-web-results` — results page reading `data/outputs/eval/*.json`: basic vs full per category, sample counts, judge and commit shown; no typed-in numbers (rule 7); adds `GET /api/evals` and `GET /api/evals/{name}`
- [ ] `p5-api-library` — endpoints for document summaries, collections and models. Summaries do not pass safety layers 2 to 4 today and cover only the first 200 chunks; the planner decides how to handle both
- [ ] `p5-web-library` — summarise, collections, model and settings in the page, matching the Streamlit app except its evaluation panel
- [ ] `p5-retire-streamlit` — only after a feature checklist against Streamlit passes: remove `src/app/`, the dependency and its docs

Demo-ready after `p5-web-serve`. If time runs short, drop from the bottom: Streamlit already covers those features.

## Constraints

Rules that apply to every task in this sprint.

- `docs/web_api.md` is the contract. If the code needs something different, stop and return to the planner.
- No retrieval or generation behaviour changes; those belong to Sprint 003. Three exceptions, all bugs: `p5-output-check`, `p5-refusal-history` and the keyword index in `p5-api-documents`.
- `src/` moves once, in `p5-backend-move`, to `apps/backend-py/src/`. The API package imports from `src/`, never the other way round.
- Everything stays offline and on `127.0.0.1`. No CDN, web fonts or telemetry.
- `query()` and `query_stream()` stay at parity (AGENTS.md rule 5).
- Streamlit keeps working until `p5-retire-streamlit`.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-12-23: Documents come before `p5-web-results`, so Streamlit is needed for less time (James). The two document tasks are each split in two, documents first, then summaries, collections and models (planner, open to change). Order after the documents: results, library, retire, because results matter more for the demo. Aim: finished work pushed by 2026-12-25 16:00 GMT+8 (James).
- 2026-12-23: The page gets the Night shift look before `p5-web-results`, so later pages start with it, plus more colour schemes with light and dark modes (James). The page may store the chosen look in `localStorage`, nothing else (planner).
- 2026-12-23: `./run.sh` starts the finished web app, `make dev` and `pnpm dev` the live one, `make streamlit` the old one. The live page uses port 8405, because 3000 is common in other projects (planner, open to change).
- 2026-12-23: The Python project moves into `apps/backend-py/` right after the demo checkpoint and before `p5-dev-commands`, so its paths change only once (James).
- 2026-12-22: `p5-web-chat` split in three smaller tasks, run one at a time in a new coder session each, to keep coder usage down.
- 2026-12-22: `p5-api` split in two so the chat page comes first; documents are added through Streamlit until `p5-web-documents`.
- 2026-12-22: Next.js + TypeScript with an `apps/` split (James).
- 2026-12-22: The page is exported to static files served by the API: one process, one address, Node needed only to build.
- 2026-12-22: The evaluation panel, with its cloud judges, is not carried over to the web app (planner, open to change).

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: write `handoff.md` and stop. Only the human, after a reviewer `PASS`,
   commits, archives the folder and ticks the entry here (AGENTS.md rule 14).
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
