# Review

**Date:** 2026-12-23
**Verdict:** `PASS`

The move and the path changes in `src/` were right. The review found six problems and fixed them in the same diff, as agreed with James for this project. The results below are from the final code.

## Findings

| # | Severity | Location | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Critical | `scripts/download_models.py`, `download_test_docs.py`, `setup_environment.py`, `examples/streamlit_launcher.py` | They imported `config` before adding the backend folder to `sys.path`, so all four stopped with `No module named 'config'`. No check in the handoff ran them | Import moved; a new test starts each one from another folder |
| 2 | Warning | `tests/test_project_paths.py` | The test for the model folders set the value that it then compared, so it could not fail. The log file and the model list were not checked either (first criterion) | Rewritten: it checks the files, the listed model and the folder that reaches the model library. Three tests fail when `resolve_path` does nothing |
| 3 | Warning | `AGENTS.md`, `README.md`, `docs/` | Most commands did not name their folder and failed from the repo root. The `README.md` install step used a `.venv` that a new clone does not have. The Structure, Environment, CI and Web app rules in `AGENTS.md` were not updated (rule 16) | Every command names its folder; the rules and the project trees are updated |
| 4 | Warning | `scripts/diagnose_rag.py` | The documented command failed without `PYTHONPATH`, also before the move | It finds the modules by itself |
| 5 | Suggestion | `scripts/setup.py` | The printed next steps did not say where to run them | Folder added |
| 6 | Suggestion | `.dockerignore` | `node_modules` matched only the root | `**/node_modules` |
| 7 | Warning | `src/rag/vectorstore.py` | Older bug, not caused by the move: when several tabs open Streamlit at the same moment after a start, one can show `Failed to initialize pipeline: bindings`. Chroma cannot be opened by several threads at once (14 of 20 tries failed with three threads). Fixed here at James's request, outside the task's scope | A lock lets one thread open the store at a time; a new test opens it from four |

## Residual risk

- CI and the release workflow only run on GitHub. Their paths were checked by reading. Windows was not tried.
- The handoff's `python -m build` was not repeated; the list of packages in `setup.py` was checked instead.
- The store was empty before the move, so "a document from before the move is still found" could not be tested with a real one. The store's location did not change, and every file recorded before the move still exists.

## Verification run

```text
make check                                   exit 0, 636 passed (627 before + 9 new), 0 skipped
check.py --skip-tests from /                 exit 0
path tests with resolve_path switched off    3 failed, as they should
frontend lint, typecheck, test, build, e2e   exit 0, 56 unit tests, 4 browser tests
./run.sh --check, ./setup.sh --check         exit 0
pip freeze, old against new .venv            no difference
files in data/ and models/ from notes.md     71 of 71 exist
apps/backend-py/data, apps/backend-py/models do not exist
docker build, run                            healthy, imports work, no .env or .venv in the image
web API, qwen2.5:7b, 1994 judgment           answer with pages 2 and 4; off-topic question refused
./run.sh in a browser                        document listed, no errors; after fix 7 also with four tabs at once
run_eval.py --domain legal --configs basic --limit 1
                                             0 errors; paths still data/eval/... and data/samples/...
```

The test document, container and image were removed again.
