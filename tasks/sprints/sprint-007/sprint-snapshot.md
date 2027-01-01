# Current Sprint: `sprint-007`

**Sprint:** `sprint-007`
**Status:** `ACTIVE`
**Dates:** 2027-01-01 → not set
**Goal:** James can present the project in five minutes with slides, has a recording as a fallback, and visitors of the repository see the app at work.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

In this order. A task without a folder gets one from the planner with `new-task.sh`.

- [x] Five-minute slide deck before the live demo (`sprints/sprint-007/tasks/p4-deck/`)
- [ ] Show a recording of the app in the README (`active/p3-readme-recording/`)
- [ ] `p3-backup-recording` — James rehearses `docs/demo_script.md` once, timed and aloud, with Wi-Fi off in Windows for step 5, then records a full run as a fallback for the interview and for the CV. Afterwards remove "not made yet" from the script
- [x] Summaries that keep cited cases apart and get names and years right (`sprints/sprint-007/tasks/p2-better-summaries/`)

## Constraints

Rules that apply to every task in this sprint.

- Every number on a slide or in a caption comes from a run in MLflow (AGENTS.md rule 7).
- The README recording shows only made-up documents, and no personal files, names, paths or keys.
- The law article of the demo is copyrighted: none of its text on slides or in the README.
- Large video files stay out of git.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2027-01-01: The deck is for 5 minutes and comes before the live demo (James).

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: fill in the task's `Outcome`, move the folder to
   `tasks/sprints/sprint-007/tasks/<task-slug>/`, tick the entry here, and log it in
   `tasks/sprints/sprint-007/completed.md`.
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
