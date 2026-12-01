# Tasks System Contract

How work is planned, done, reviewed and archived. Roles (planner → coder → reviewer → human) and verdicts are defined in `AGENTS.md`; this file says where their files live and how sprints move.

```mermaid
flowchart LR
    B[todo.md\nbacklog] -->|human pulls| S[current_sprint.md\nACTIVE]
    S --> T[active/slug/task.md\nplanner]
    T --> C[notes.md + handoff.md\ncoder]
    C --> R[review.md\nreviewer]
    R -->|CHANGES REQUESTED| C
    R -->|PASS| H[human commits\n+ archives]
    H --> A[sprints/sprint-NNN/tasks/slug]
```

## Directory conventions

```
tasks/
  index.md               this contract
  current_sprint.md      the ONLY list of work in scope right now (ACTIVE or IDLE)
  todo.md                backlog: later sprints + deferred — not in scope
  active/
    _template/           task.md · notes.md · handoff.md · review.md
    <slug>/              one folder per current-sprint task
  sprints/
    _template/           sprint.md · completed.md · current_sprint.md
    sprint-NNN/
      sprint.md          retrospective
      completed.md       chronological log of finished work
      sprint-snapshot.md current_sprint.md as it was at close
      tasks/<slug>/      archived task folders
  done/<slug>/           tasks finished or dropped outside any sprint (incl. legacy-todo/)
  scripts/               new-sprint.sh · new-task.sh · new-project-tasks.sh
```

Slug = phase + short name, kebab-case, e.g. `p1-golden-sets`.

## Context loading

1. Always read `AGENTS.md`, this file, then `current_sprint.md`.
2. Load only the task folder you are working on.
3. Read `todo.md` only when planning the next sprint; `sprints/` and `done/` only when reviewing history.
4. `README.md`, `docs/architecture.md` and `docs/lessons.md` are reference — read the sections your task points to.

## During a sprint

- **Planner** creates a task with `tasks/scripts/new-task.sh <slug> --title "…"` (or `/new-task`), then fills `task.md`. Never pulls from `todo.md` unless the human says so.
- **Coder** works only on tasks listed in `current_sprint.md`; writes `notes.md` while working and `handoff.md` when it stops. Blocker → add it under Blockers and stop.
- **Reviewer** produces findings; the main agent persists them to `review.md` with a verdict.
- **Human**, on `PASS`: commits (`/commit`), archives the folder (`/finish-task`), ticks the entry in `current_sprint.md`, logs it in `sprints/sprint-NNN/completed.md`.

Agents never move task folders, tick sprint entries or commit — only the human does, after a `PASS`.

## Sprint lifecycle

Open (creates `sprints/sprint-NNN/`, marks `current_sprint.md` ACTIVE):
```bash
tasks/scripts/new-sprint.sh open
```
Close (snapshots `current_sprint.md`, archives every folder left in `active/`, resets to IDLE):
```bash
tasks/scripts/new-sprint.sh close
```

At close:
1. Write `sprints/sprint-NNN/sprint.md` (results, lessons, velocity = planned vs passed review).
2. Unfinished tasks: carry into the next sprint or return to `todo.md` — say which in the retro.
3. Distill durable lessons into `docs/lessons.md` or the relevant doc — not into the retro alone.
4. Open the next sprint, pulling from `todo.md`.

## Creating tasks

- For this sprint: `new-task.sh` (folder in `active/` + line in `current_sprint.md`).
- For later: a line in `todo.md` under the right sprint heading.
