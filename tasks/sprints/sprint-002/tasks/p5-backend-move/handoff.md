# Handoff: p5-backend-move

## What changed

- Moved the Python project folders into `apps/backend-py/` with `git mv`, and renamed `apps/backend/` to `apps/backend-py/api/` as package `api`.
- Added `config.resolve_path()` and routed vector storage, both caches, security logging, model listing, llama.cpp model loading, and embedding/reranker model caches through it.
- Added `tests/test_project_paths.py`; it failed before `resolve_path` was added and passed after it was implemented.
- Built `apps/backend-py/.venv` from the exact old `.venv` package freeze and updated backend, launcher, setup, Docker, CI, release, Playwright and documentation paths.
- Updated `setup.py` to package the `api` and `src` namespaces.
- Updated Streamlit launch commands to `python -m streamlit run ...` and API startup to `python -m api`.

## Acceptance output

- Before move: `python scripts/check.py` passed format and lint and ran 627 passing unit tests with 14 integration tests deselected.
- Before move: `find data models -type f | sort` found 71 files; the complete list is recorded in `notes.md`.
- Resolve-path test: first run failed with `ImportError: cannot import name resolve_path`; after implementation it passed 2 tests.
- Pip freeze: `diff -u <(.venv/bin/python -m pip freeze) <(apps/backend-py/.venv/bin/python -m pip freeze)` produced no output and ended 0.
- Misplaced stores: `apps/backend-py/data` and `apps/backend-py/models` do not exist.
- Root/backend check: `apps/backend-py/.venv/bin/python apps/backend-py/scripts/check.py` passed format, lint and 629 unit tests with 14 integration tests deselected.
- Backend-folder check: `apps/backend-py/.venv/bin/python scripts/check.py` passed the same 629-unit-test suite; 14 integration tests were deselected.
- `./run.sh --check`: exit 0; virtualenv, dependencies, Ollama and port 8501 were ready.
- `make check`: exit 0; all three checks passed.
- `make test`: exit 0; 629 passed, 14 deselected.
- `apps/backend-py/.venv/bin/python scripts/setup.py --check`: exit 0.
- `apps/backend-py/.venv/bin/python scripts/run_eval.py --help`: exit 0.
- `./setup.sh --check`: exit 0.
- Frontend `pnpm lint`: exit 0.
- Frontend `pnpm typecheck`: exit 0.
- Frontend `pnpm test`: exit 0; 56 tests passed.
- Frontend `pnpm build`: exit 0; static routes built successfully.
- Frontend `PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e`: exit 0; 4 browser tests passed.
- `python -m api`: server started at `127.0.0.1:8404`; `/api/health` returned `{"status":"ok"}`.
- `./run.sh`: opened Streamlit and `/_stcore/health` returned `ok`; the process was then stopped.
- `docker compose config`: exit 0; valid config.
- Docker build: exit 0 for image `rag-404-p5-backend-move`; `docker compose config` was valid.
- Docker runtime: container `p5-backend-move-check` became `running healthy`, its working directory was `/app/apps/backend-py`, and `docker exec p5-backend-move-check python -c "import src.app.streamlit_app"` returned `import-ok`.
- Docker cleanup: container `p5-backend-move-check` and image `rag-404-p5-backend-move` were removed after verification.
- Package build in a temporary environment: exit 0; an isolated wheel and sdist were built, and wheel inspection found both `api/` and `src/`; dist/build/egg-info outputs were removed.
- `git grep -nE "apps[./]backend([^-]|$)" -- . ':!tasks'`: no matches.
- `git grep -n "streamlit run" -- . ':!tasks'`: only `python -m streamlit run` commands.
- Old folders and root Python project files are absent.
- `git status --short`: no environment, build output or data files; `.venv`, `dist`, `build`, `coverage.xml` and misplaced backend `data/models` are absent.

## Docker status

- Docker build, container health, working-directory import and cleanup all completed successfully.
