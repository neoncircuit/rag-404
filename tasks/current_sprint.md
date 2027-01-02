# Current Sprint: `sprint-009`

**Sprint:** `sprint-009`
**Status:** `ACTIVE`
**Dates:** 2027-01-02 → open
**Goal:** The model is never given a made-up case citation or year of decision together with a question or a summary.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

- [x] Drop citations that the model made up (`sprints/sprint-009/tasks/p2-overview-citation/`)

## Constraints

Rules that apply to every task in this sprint.

- No new wording in `config/prompt_templates.yaml`: the measured results belong to the present wording.
- Files in `data/samples/` belong to James. Do not change, move or commit them.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- <None>

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: fill in the task's `Outcome`, move the folder to
   `tasks/sprints/sprint-009/tasks/<task-slug>/`, tick the entry here, and log it in
   `tasks/sprints/sprint-009/completed.md`.
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
