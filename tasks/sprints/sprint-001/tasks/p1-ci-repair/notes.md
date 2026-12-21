# Scratchpad & Notes

## Observations

- The CI workflow had three `main`/`develop` branch references; pull request only named `main`.
- The requirements file used `ruff>=0.4.0`; it is now pinned to `ruff==0.17.8`.
- `ruff format` reformatted both scoped Markdown files.
- Shell scripts required staged index mode changes because `core.fileMode=false`.

## Attempted Approaches

- Activated `.venv`; it existed, so setup.py was not run.
- Installed/confirmed `ruff==0.17.8`, then ran the two-file Markdown format command.

## Blockers / Questions

- Post-push GitHub Actions confirmation cannot be performed locally; it requires a human push.
- First real matrix run may expose OS/Python failures, but this task explicitly says not to fix them here.

## References

- `.github/workflows/ci.yml`
- `requirements.txt`
- `docs/fine_tuning_guide.md`
- `docs/module3_rag_pipeline.md`
- `run.sh`
- `setup.sh`
- `tasks/scripts/new-task.sh`
- `tasks/scripts/new-sprint.sh`
- `tasks/scripts/new-project-tasks.sh`
