# Current Sprint: `sprint-003`

**Sprint:** `sprint-003`
**Status:** `ACTIVE`
**Dates:** 2026-12-24 → 2026-12-25
**Goal:** `full` stops losing to `basic`, and the *Caparo* and injection failures from the legal baseline are fixed without any category getting worse.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

- [x] Judge answers against the expected notes (`sprints/sprint-003/tasks/p2-judge-reference/`)
- [x] Refuse questions that tell the model to ignore its sources (`sprints/sprint-003/tasks/p2-injection-guard/`)
- [x] Protect answers from instructions hidden in documents (`sprints/sprint-003/tasks/p2-document-injection/`)
- [x] Keep footnotes apart from the main text (`sprints/sprint-003/tasks/p2-footnote-region/`)
- [x] Give the re-ranker more results to choose from (`sprints/sprint-003/tasks/p2-rerank-candidates/`)

## Constraints

Rules that apply to every task in this sprint.

- Only the tasks above are in scope. The rest of Sprint 003 stays in `tasks/todo.md` until James pulls it.
- New retrieval and generation features ship off by default, with tests for both states (AGENTS.md rule 4).
- `query()` and `query_stream()` stay at parity (rule 5).
- Results judged before and after `p2-judge-reference` are not compared on completeness.
- A cloud judge is used only after James agrees to that run.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-12-24: Sprint opened with `p2-judge-reference` only, because later fixes need a judge that can tell a wrong answer from a right one (James).

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: write `handoff.md` and stop. Only the human, after a reviewer `PASS`,
   commits, archives the folder and ticks the entry here (AGENTS.md rule 14).
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
