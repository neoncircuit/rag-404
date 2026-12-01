@AGENTS.md

## Roles

One session, one role — state it in your first message.

- **Planner** — creates `tasks/active/<slug>/task.md` using `tasks/scripts/new-task.sh`.
- **Coder** — implements only the active task and writes `notes.md` / `handoff.md`.
- **Reviewer** — checks the diff and persists findings to `tasks/active/<slug>/review.md`.
- **Human** — commits only on `PASS`, then archives the task and updates the sprint log.

Verdicts: PASS · CHANGES REQUESTED · BLOCKED (definitions in AGENTS.md).
Never hand-edit the task tree. Never push unless explicitly asked.

Read `docs/architecture.md` before touching the pipeline or retrieval code.

## Delegation budget

Delegate only when a specialized subagent is available and its report is smaller
than the context it saves. Do not assume named Claude Code agents or slash
commands exist; use the repository scripts and task files as the source of truth.
