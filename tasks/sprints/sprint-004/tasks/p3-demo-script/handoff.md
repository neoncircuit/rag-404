# Handoff: p3-demo-script

## Changed

- New `docs/demo_script.md`: preparation, five steps with what to ask, see and say, what to do when something goes wrong, known limits, evidence.
- `REFUSE_INJECTION` overrides `security.query.refuse_injection` (`config/__init__.py`). `run.sh --demo` sets it. New `tests/test_config_environment.py` (7 tests).
- Docs: README, setup guide, architecture, AGENTS.md, `.env.example` (commented out).
- `tasks/todo.md`: `p2-source-name`.

No new dependencies. A normal `./run.sh` behaves as before.

## Run

- `make check` exits 0.
- 40 complete chats, one browser walk through all steps, one run without network, one normal start with the guard off. Details in `notes.md`.

## Not run

- Wi-Fi switched off in Windows, with a browser in Windows.
- The spoken timing: 5 minutes is an estimate, nobody has read it aloud.
- llama.cpp and Docker.
- `pnpm e2e`: no page code changed.

## Deviations from task.md

- None. `p3-backup-recording` does not exist yet, and the script says so.
