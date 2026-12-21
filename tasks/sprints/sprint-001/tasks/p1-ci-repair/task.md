# Task: Make CI run on master and pass the format check

**Sprint:** `sprint-001`
**Created:** 2026-12-21

## Goal

Pushes and PRs to `master` trigger GitHub CI, and `python scripts/check.py` exits 0 on a fresh clone with the same ruff version locally and in CI. The documented shell scripts run directly on a fresh Linux clone.

## Constraints & Context

- `.github/workflows/ci.yml` names `main`/`develop`, but the only remote branch is `master`, so the CI workflow has no recorded runs. Three places need changing: `push.branches`, `pull_request.branches`, and the `build` job's `if: github.ref == 'refs/heads/main'` (left alone, the Docker build would be skipped silently).
- `requirements.txt` has `ruff>=0.4.0` and CI runs a bare `pip install ruff`, so both drift to the latest release. On 2026-12-21 a fresh setup installed 0.17.8, which also formats Python blocks in Markdown and fails on `docs/fine_tuning_guide.md` and `docs/module3_rag_pipeline.md`. Versions 0.14.0 and 0.15.0 pass.
- Baseline with ruff 0.17.8: lint PASS, 406 unit tests PASS, format FAIL (those 2 files only).
- `requirements.txt` is the single source of the ruff version; CI reads it from there, not from a second hardcoded number.
- Git stores `run.sh`, `setup.sh` and `tasks/scripts/{new-task,new-sprint,new-project-tasks}.sh` as `100644`, so documented commands such as `./run.sh` and `tasks/scripts/new-task.sh` fail with "Permission denied" on a fresh clone. This is a mode change only; do not edit their contents. `core.fileMode` is `false` in this checkout, so git ignores a plain `chmod`; `git update-index --chmod=+x` is required.
- Files in scope: `.github/workflows/ci.yml`, `requirements.txt`, the two docs above, and the mode of the five shell scripts. No changes to `src/`, `tests/`, `scripts/` or `release.yml`.
- Do not rename the branch. Do not narrow the OS/Python test matrix.
- The first real run may expose Windows/macOS failures. Record them in `handoff.md` or a follow-up; do not fix them here.

## Acceptance Criteria

- [x] `ci.yml` triggers on push and pull_request to `master`, and the `build` job condition is `refs/heads/master`.
- [x] `grep -nE "\bmain\b|develop" .github/workflows/ci.yml` returns nothing.
- [x] `requirements.txt` pins `ruff==0.17.8`, and the CI lint job installs that version by reading `requirements.txt`.
- [x] `git diff` for the two docs files shows only `ruff format` changes.
- [x] With `.venv` active, `ruff --version` prints 0.17.8 and `python scripts/check.py` exits 0 (406 or more tests passed).
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only `ci.yml`, `requirements.txt`, the two docs, `run.sh` and `setup.sh`.
- [x] `git ls-files -s run.sh setup.sh tasks/scripts/` shows `100755` for all five scripts, and `git diff HEAD --stat -- '*.sh'` shows 0 content lines changed.
- [x] `tasks/scripts/new-task.sh --help` exits 0 when run directly.
- [x] `handoff.md` lists the post-push check under "not run": the human pushes, then confirms a run appears with `gh run list --workflow ci.yml`.

## Plan

1. Pin ruff in `requirements.txt`; make the CI lint job install the pinned line, e.g. `pip install "$(grep '^ruff==' requirements.txt)"`.
2. Update the three branch references in `ci.yml`.
3. Run `ruff format docs/fine_tuning_guide.md docs/module3_rag_pipeline.md`.
4. Run `chmod +x` and `git update-index --chmod=+x` on the five scripts (this stages the mode change; do not commit).
5. Run `python scripts/check.py`, then write `handoff.md`.

## Status

`done`

## Outcome

Closed 2026-12-21, review PASS with no findings. CI had never run because the
workflow named `main`/`develop` while the only branch is `master`. An unpinned
ruff also broke the format check on a fresh install, once newer versions began
formatting Python blocks in Markdown. Lessons: pin formatters, and after changing
CI triggers confirm that a run actually appears. With `core.fileMode=false`,
script permissions need `git update-index --chmod=+x`.
