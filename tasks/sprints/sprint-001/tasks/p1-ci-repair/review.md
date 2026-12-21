# Review

**Date:** 2026-12-21
**Verdict:** `PASS`

## Findings

None. All nine acceptance criteria were checked independently against the working
tree, not taken from `handoff.md`. The unticked last criterion in `handoff.md` is
met: it only asks for the post-push check to be listed under "Not run", and it is.

## Residual risk

- GitHub CI has not run. After pushing, confirm a run appears with
  `gh run list --workflow ci.yml`.
- The first run covers Windows, macOS and Python 3.11/3.12, plus the Docker build.
  None of these were tested locally (local run: Linux, Python 3.10). Failures there
  are follow-up work, per `task.md`.

## Verification run

```text
python scripts/check.py                 exit 0; format, lint, tests PASS; 406 passed, 16 deselected
ruff --version                          0.17.8
ci.yml parsed as YAML                   push/pull_request: [master]; build if: refs/heads/master
grep main|develop in ci.yml             no matches
requirements.txt                        ruff==0.17.8, read by the CI lint job
git diff HEAD (two docs files)          formatting changes only
git diff HEAD --name-only (non-tasks)   the six expected files only
git ls-files -s (five scripts)          all 100755, blob hashes unchanged
tasks/scripts/new-task.sh --help        exit 0, run directly
```
