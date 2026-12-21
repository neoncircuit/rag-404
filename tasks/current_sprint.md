# Current Sprint: `sprint-002`

**Sprint:** `sprint-002`
**Status:** `ACTIVE`
**Dates:** 2026-12-22 → not set
**Goal:** The project can be shown to an interviewer in a browser, still fully offline.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

- [ ] Web app rules and API contract (`active/p5-web-rules/`)
- [ ] Per-call stream results (`active/p5-stream-result/`)

Next, in this order. A task has no folder until the planner creates it with `new-task.sh`; the planner then replaces its line here.

- [ ] `p5-output-check` — the layer 4 topic check strips punctuation before comparing words, so short questions such as "Who was the plaintiff?" no longer get a false safety warning; tests for those and for a truly off-topic answer; `query()` / `query_stream()` parity
- [ ] `p5-api` — endpoints for chat (sources, streamed tokens, then validation), documents, collections, models, settings, status; tests with fakes for every endpoint, foreign `Host`/`Origin` rejected, upload size and type limits, busy reply, refusal and blocked-injection responses
- [ ] `p5-web-chat` — chat page: streaming, sources with page and score, refusal and safety warnings, domain disclaimer; component tests; a browser check shows no request leaves `127.0.0.1`. **Demo checkpoint**
- [ ] `p5-dev-commands` — `make dev` and `pnpm dev` start API + frontend with live reload; `run.sh` builds the frontend when needed and repairs `node_modules` from the lockfile; CI job for frontend lint, types, tests and build; Docker image builds both
- [ ] `p5-web-results` — results page reading `data/outputs/eval/*.json`: basic vs full per category, sample counts, judge and commit shown; no typed-in numbers (rule 7)
- [ ] `p5-web-documents` — upload, extraction preview, summarise, delete, collections, model and settings, matching the Streamlit app except its evaluation panel; deleting a document also removes it from the keyword index, with a test that hybrid search no longer finds it
- [ ] `p5-retire-streamlit` — only after a feature checklist against Streamlit passes: remove `src/app/`, the dependency and its docs

Demo-ready after `p5-web-chat`. If time runs short, drop from the bottom: Streamlit already covers those features.

## Constraints

Rules that apply to every task in this sprint.

- `docs/web_api.md` is the contract. If the code needs something different, stop and return to the planner.
- No retrieval or generation behaviour changes; those belong to Sprint 003. Two exceptions, both bugs: `p5-output-check` and the keyword index in `p5-web-documents`.
- `src/` does not move. `apps/` imports from `src/`, never the other way round.
- Everything stays offline and on `127.0.0.1`. No CDN, web fonts or telemetry.
- `query()` and `query_stream()` stay at parity (AGENTS.md rule 5).
- Streamlit keeps working until `p5-retire-streamlit`.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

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
