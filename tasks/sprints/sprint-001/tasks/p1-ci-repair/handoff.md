# Handoff

Written by the coder when implementation stops. The reviewer treats everything here
as a claim to verify, not as fact.

## What changed

| File | Change |
| --- | --- |
| `.github/workflows/ci.yml` | Changed push and pull request triggers to `master`; changed the Docker build condition to `refs/heads/master`; made the lint job install ruff from `requirements.txt`. |
| `requirements.txt` | Pinned ruff to `ruff==0.17.8`. |
| `docs/fine_tuning_guide.md` | Applied `ruff format` Markdown formatting changes only. |
| `docs/module3_rag_pipeline.md` | Applied `ruff format` Markdown formatting changes only. |
| `run.sh` | Changed git index mode to `100755`; no content changes. |
| `setup.sh` | Changed git index mode to `100755`; no content changes. |
| `tasks/scripts/new-task.sh` | Changed git index mode to `100755`; no content changes. |
| `tasks/scripts/new-sprint.sh` | Changed git index mode to `100755`; no content changes. |
| `tasks/scripts/new-project-tasks.sh` | Changed git index mode to `100755`; no content changes. |
| `tasks/active/p1-ci-repair/notes.md` | Added implementation scratch observations and verification notes. |

## How to verify

Commands run, with their actual results.

```text
source .venv/bin/activate && ruff --version && python scripts/check.py
# ruff 0.17.8
# 151 files already formatted
# All checks passed!
# 406 passed, 16 deselected in 42.25s
# All 3 checks passed.
# Exit 0
```

```text
grep -nE '\bmain\b|develop' .github/workflows/ci.yml || true
# No output; exit 0
```

```text
grep -n '^ruff==' requirements.txt
# 35:ruff==0.17.8
```

```text
git diff HEAD -- docs/fine_tuning_guide.md docs/module3_rag_pipeline.md
# Only the ruff-format changes shown in the diff: a Python return expression was collapsed and one Markdown code comment spacing changed.
```

```text
git diff HEAD --name-only | grep -v '^tasks/'
# .github/workflows/ci.yml
# docs/fine_tuning_guide.md
# docs/module3_rag_pipeline.md
# requirements.txt
# run.sh
# setup.sh
```

```text
git ls-files -s run.sh setup.sh tasks/scripts/
# 100755 run.sh
# 100755 setup.sh
# 100755 tasks/scripts/new-project-tasks.sh
# 100755 tasks/scripts/new-sprint.sh
# 100755 tasks/scripts/new-task.sh
```

```text
git diff HEAD --stat -- '*.sh'
# run.sh                             | 0
# setup.sh                           | 0
# tasks/scripts/new-project-tasks.sh | 0
# tasks/scripts/new-sprint.sh        | 0
# tasks/scripts/new-task.sh          | 0
# 5 files changed, 0 insertions(+), 0 deletions(-)
```

```text
tasks/scripts/new-task.sh --help >/dev/null 2>&1; printf 'exit=%s\n' "$?"
# exit=0
```

## Acceptance criteria

- [x] `ci.yml` triggers on push and pull_request to `master`, and the `build` job condition is `refs/heads/master` — verified by reading `.github/workflows/ci.yml`: push and pull request both contain `branches: [master]`, and build contains `if: github.ref == 'refs/heads/master'`.
- [x] `grep -nE "\bmain\b|develop" .github/workflows/ci.yml` returns nothing — command returned no output and exit 0.
- [x] `requirements.txt` pins `ruff==0.17.8`, and the CI lint job installs that version by reading `requirements.txt` — `grep -n '^ruff==' requirements.txt` printed `35:ruff==0.17.8`; CI contains `pip install "$(grep '^ruff==' requirements.txt)"`.
- [x] `git diff` for the two docs files shows only `ruff format` changes — verified by reading the complete diff for both files; no content outside Markdown/Python formatting changes was found.
- [x] With `.venv` active, `ruff --version` prints 0.17.8 and `python scripts/check.py` exits 0 (406 or more tests passed) — verified: `ruff 0.17.8`; format/lint/unit-test checks passed; `406 passed, 16 deselected`.
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only `ci.yml`, `requirements.txt`, the two docs, `run.sh` and `setup.sh` — verified; output contained exactly those six paths.
- [x] `git ls-files -s run.sh setup.sh tasks/scripts/` shows `100755` for all five scripts, and `git diff HEAD --stat -- '*.sh'` shows 0 content lines changed — verified; all five entries are `100755`, and `git diff` reports 0 insertions and 0 deletions.
- [x] `tasks/scripts/new-task.sh --help` exits 0 when run directly — direct execution returned `exit=0`.
- [ ] `handoff.md` lists the post-push check under "not run": the human pushes, then confirms a run appears with `gh run list --workflow ci.yml` — this item is recorded under Not run below; it can only be performed after the human pushes.

## Not run

- Post-push CI check: the human must push the changes, then confirm a run appears with:

```bash
  gh run list --workflow ci.yml
```

  This is not run in this local coding session. The first real matrix run may expose Windows/macOS failures; per task.md, record them and do not fix them in this task.

## Deviations from task.md

- None.

## Open questions

- None.
