# Current Sprint: `sprint-001`

**Sprint:** `sprint-001`
**Status:** `ACTIVE`
**Dates:** 2026-11-29 → 2026-12-06
**Goal:** GitHub shows the real project, and we have a measured baseline (basic vs full features, legal) on a verified golden set.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

- [x] Repo hygiene before push (`sprints/sprint-001/tasks/p0-repo-hygiene/`)
- [x] Golden eval set (legal) (`sprints/sprint-001/tasks/p1-golden-sets/`)
- [x] NDCG, hit rate, refusal metric, judge retry (`sprints/sprint-001/tasks/p1-eval-metrics/`)
- [x] Unified eval runner with MLflow + JSON results (`sprints/sprint-001/tasks/p1-eval-runner/`)
- [x] Baseline eval run (basic vs full) (`sprints/sprint-001/tasks/p1-baseline-run/`)
- [x] Make CI run on master and pass the format check (`sprints/sprint-001/tasks/p1-ci-repair/`)

## Constraints

Rules that apply to every task in this sprint.

- No retrieval/generation behaviour changes this sprint — measure first; fixes are Sprint 003.
- `p0-repo-hygiene` passes review and is pushed before any Phase 1 code lands.
- Golden-set expected answers are verified by James against the source documents; an agent draft alone does not count.
- Eval judge is Gemini 3.5 Flash-Lite, changed from 2.5 Flash on 2026-12-22 (no Qwen self-judging). Cloud judge stays opt-in and off in default config (AGENTS.md rule 1).
- Every eval run logs to MLflow and writes results JSON (AGENTS.md rule 7).
- Suggested order: p0-repo-hygiene → p1-golden-sets (James, in parallel with) p1-eval-metrics → p1-eval-runner → p1-baseline-run.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- `.claude/` (commands, agents, `rules/docs.md`) was not copied from the template, and `.gitignore` ignores all of `.claude/`. `/review`, `/commit`, `/finish-task` and the planner subagent referenced in `CLAUDE.md` won't work until James copies it in (decision on gitignore in `p0-repo-hygiene`).

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-11-29: Adopted the sprint/task system; old flat `todo.md` archived to `done/legacy-todo/`, lessons moved to `docs/lessons.md`, old CLAUDE.md content ported into `AGENTS.md`.
- 2026-11-29: Workflow — this Claude session plans and reviews; Cursor/OpenCode code, one task at a time.
- 2026-12-22: Medical golden set and baseline moved to Sprint 003 (James); the CDC PDFs could not be downloaded. This sprint closes on the legal baseline.
- 2026-12-22: Judge changed to `gemini-3.5-flash-lite` on the Gemini API: James's key is from AI Studio, and Google closed `gemini-2.5-flash` to new users. Later comparisons must use this same judge.

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: write `handoff.md` and stop. Only the human, after a reviewer `PASS`,
   fills `Outcome`, commits, moves the folder to `tasks/sprints/sprint-001/tasks/<task-slug>/`,
   ticks the entry here and logs it in `tasks/sprints/sprint-001/completed.md` (AGENTS.md rule 14).
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
