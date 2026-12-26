# Current Sprint: `sprint-004`

**Sprint:** `sprint-004`
**Status:** `ACTIVE`
**Dates:** 2026-12-25 → not set
**Goal:** One command makes the app ready for a demo of about 5 minutes that never depends on luck.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

In this order. A task has no folder until the planner creates it with `new-task.sh`; the planner then replaces its line here.

- [x] Prepare the demo with one command (`sprints/sprint-004/tasks/p3-prepare-demo/`)
- [x] Demo script (`sprints/sprint-004/tasks/p3-demo-script/`)
- [x] Keep file paths out of answers (`sprints/sprint-004/tasks/p2-source-name/`)
- [x] Compare mode (`sprints/sprint-004/tasks/p3-compare-mode/`)
- [x] Switch for blocking suspicious questions (`sprints/sprint-004/tasks/p3-guard-switch/`)
- [ ] `p3-backup-recording` — James records a full run as a fallback

## Constraints

Rules that apply to every task in this sprint.

- Only the tasks above are in scope. The fixes left over from Sprint 003 stay in `tasks/todo.md`.
- No changes to how answers are found or written. The demo shows the system as it was measured.
- The demo runs offline and on `127.0.0.1`, and does not touch James' own collections.
- Questions in the demo script are ones the real model answered correctly several times in a row. Known weak questions are left out or shown as known limits.
- Scores shown in the demo come from logged runs (AGENTS.md rule 7).

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-12-25: Sprint opened with the four tasks of its backlog plan (James).
- 2026-12-25: `p3-compare-mode` comes after the demo script and shows no route reason, because the query router was not built. It no longer uses the footnote question, because that failure did not come back (planner, open to change).
- 2026-12-25: `p2-source-name` taken into the sprint as an exception to "no changes to how answers are written", because the demo could show a file path (James).
- 2026-12-26: `p3-guard-switch` added before the recording, because it changes what the demo shows (James). It decides only whether a question is refused, so answers are still written as measured.

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: write `handoff.md` and stop. Only the human, after a reviewer `PASS`,
   commits, archives the folder and ticks the entry here (AGENTS.md rule 14).
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
