# Task: Move the Python code to apps/backend-py

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

All Python code lives in `apps/backend-py/` with its own `.venv`, next to `apps/frontend-ts/`. The app behaves as before and still finds the existing documents, models and results.

## Constraints & Context

- This is one task: a half-finished move leaves nothing that runs.
- Tried on 2026-12-23 in a scratch copy, with the path changes below in `config/` and `src/`: all 626 tests and the 4 browser tests pass, and the stores and the embedding model are found from an unrelated folder.
- No behaviour changes, refactoring or dependency changes.
- Never move, delete or rewrite anything in `data/`, `models/` or `.env`. Never read `.env`.
- Do not delete the old `.venv` in the repo root. James does that after the review.
- Out of scope: `make dev` for the web app, `pnpm dev`, a CI job for the frontend, the page in Docker (`p5-dev-commands`).

## Design

### What goes where

| Place | Contents |
|---|---|
| `apps/backend-py/` | `src/`, `config/`, `scripts/`, `tests/`, `examples/`, `notebooks/`, `requirements.txt`, `requirements-ocr.txt`, `pytest.ini`, `ruff.toml`, `setup.py`, `.venv` |
| `apps/backend-py/api/` | today's `apps/backend/`, imported as `api` and started with `python -m api` |
| Repo root, unchanged place | `data/`, `models/`, `docs/`, `tasks/`, `.env`, `.env.example`, `.envrc`, `.python-version`, `run.sh`, `Makefile`, `setup.sh`, `setup.bat`, `dockerfile`, `docker-compose.yaml` |

Use `git mv`. Delete `apps/__init__.py`. The old root folders and `apps/backend/` stay behind with only `__pycache__`, and Python can still import them by mistake: check that nothing else is in them, then remove them. Backend commands run inside `apps/backend-py/`, as frontend commands run inside `apps/frontend-ts/`. `run.sh`, `make` and `setup.sh` still run from the root.

### Data and model paths: the main risk

Many paths are relative to the current folder. After only moving the files, the app runs without an error but creates a second, empty `apps/backend-py/data/`: the documents seem to be gone.

- `config/__init__.py`: `PROJECT_ROOT` keeps its meaning, the repo root, so it becomes `CONFIG_DIR.resolve().parents[2]`. Add `resolve_path(path)`, which returns `PROJECT_ROOT / path`; an absolute path stays as it is.
- Use it where the path is opened: `ChromaVectorStore`, both classes in `src/utils/cache.py`, `SecurityLogger`, `list_available_models`, `LlamaCppClient.load_model`, and the cache folders in `LocalEmbeddingClient` and `CrossEncoderReranker`.
- **Do not change `src/eval/`.** Evaluation puts the document path into the prompt (`Source: data/samples/...`) and into the results JSON. An absolute path would change the answers, make old results incomparable and record James's home folder. Instead `scripts/run_eval.py` changes to `PROJECT_ROOT` before it runs, so its path options stay relative to the repo root.
- Scripts and examples that use `Path("models")` or `Path("data/...")` use `resolve_path`: `download_models.py`, `download_test_docs.py`, `setup_environment.py`, `examples/streamlit_launcher.py`.
- A document path that a user types, as in `diagnose_rag.py`, stays relative to their current folder.
- Tests: `test_golden_sets.py`, `test_web_fixtures.py` and `test_real_documents.py` look for the repo root. A wrong path in `test_golden_sets.py` can skip a test instead of failing it.

### Everything else that breaks

- **`.venv`.** It contains absolute paths, so it cannot be moved. A fresh install from `requirements.txt` could pull newer versions, so copy the exact ones: `pip freeze` in the old one, `python3.10 -m venv apps/backend-py/.venv`, then install from that list. Tried: identical result in 5 minutes with pip's cache. Keep the list out of git. Your shell probably still has the old one active: call `apps/backend-py/.venv/bin/python` by its path.
- **`run.sh`**: `.venv`, requirements, `repair_deps.py`, the config file it reads, the Streamlit path. Start Streamlit with `apps/backend-py/` as the current folder. `data/` and `models/` are still created in the root.
- **`Makefile`, `.envrc`, `setup.sh`, `setup.bat`**: new paths. `.envrc` in the root also covers the subfolders.
- **`scripts/setup.py`**: needs both folders. `.venv`, requirements and config are in the backend; `.env`, `.envrc`, `data/` and `models/` are in the root. Correct the printed instructions, also in `repair_deps.py`.
- **`scripts/check.py`**: works from any folder, and runs ruff and pytest with `sys.executable -m`, so it never uses tools from another environment.
- **Streamlit start command.** `streamlit run src/app/streamlit_app.py`, used by the Docker image and the docs, already fails today with `No module named 'src'`. `python -m streamlit run ...` works. Use that everywhere.
- **Docker.** The build context stays the repo root. Copy only `apps/backend-py/` to `/app/apps/backend-py/` and work from there; data and models stay at `/app/data` and `/app/models`. Fix the config mount in `docker-compose.yaml`. The health check uses `curl`, which the image does not have: use Python. Add a `.dockerignore` for `.venv`, `.env`, `__pycache__`, `node_modules`, `data` and `models`.
- **CI**: working folder, pip cache key, `--cov=api`, coverage file. The step that creates data folders stays in the root. **Release**: the build folder and `dist/*`.
- **`apps/frontend-ts/`**: `cwd` in `playwright.config.ts`, and two comments that name `apps/backend/events.py`.

### Docs

- Every command in `README.md`, `AGENTS.md` and `docs/` works as written, with its folder in the label line. The browser test command becomes `PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e`.
- Do not rewrite the roughly 200 mentions of `src/...`, `config/...` and similar in running text. Say once in `AGENTS.md` (Layout), `README.md` and `docs/architecture.md` that these are relative to `apps/backend-py/`.
- Update the rest of `AGENTS.md` too: Structure, Web app, Layout, Allowed dependencies, Env. Also the project tree in `README.md`, `docs/web_api.md`, and in `docs/lessons.md` the lines on the project root, direnv and `events.py`.
- Add the relative path trap to `docs/lessons.md`.
- `docs/setup_guide.md`: people with an older clone get a new `.venv`, must run `direnv allow` once, and can delete the old one.

## Files in scope

Everything named above. In `src/`, only the seven files under "Data and model paths" and the docstring of `src/app/streamlit_app.py`.

## Acceptance Criteria

Before you move anything, record the result of `python scripts/check.py` (passed and skipped) and the output of `find data models -type f | sort` in `notes.md`.

Nothing lost:

- [x] A new test sets `config.PROJECT_ROOT` to one temporary folder and the current folder to another. The vector store, both caches, the security log, the model list, and the cache folders given to the embedding and reranker models are all in the first; the second stays empty. An absolute path stays unchanged. Show in `handoff.md` that it fails without `resolve_path`.
- [x] After all checks, `apps/backend-py/data` and `apps/backend-py/models` do not exist, and every file from the recorded `find` list still does.
- [x] `git diff HEAD -M --name-status` shows every moved file as a rename. In `src/`, only the eight files in scope are below `R100`. `src/eval/` and `src/rag/pipeline.py` are `R100`.
- [x] `pip freeze` in the new `.venv` equals that of the old one.

Everything runs:

- [x] `apps/backend-py/.venv/bin/python apps/backend-py/scripts/check.py` exits 0 from the repo root and from `apps/backend-py/`. As many tests pass as before plus the new ones, and no more are skipped.
- [x] `./run.sh --check`, `make check` and `make test` exit 0, and `./run.sh` opens the Streamlit app without an error on the page.
- [x] `python -m api` serves the built page and `/api/health`. In `apps/frontend-ts/`, `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build` and `pnpm e2e` exit 0.
- [x] `python scripts/setup.py --check` and `python scripts/run_eval.py --help` exit 0 inside `apps/backend-py/`, and `./setup.sh --check` exits 0 in the root.
- [x] `docker compose config` is valid and `docker build -f dockerfile .` succeeds. A container from it becomes healthy, and `docker exec <container> python -c "import src.app.streamlit_app"` works in its working folder. Remove only the container and image you made.
- [x] `python -m build` in `apps/backend-py/`, run in a temporary environment, makes a package that contains `api` and `src`. Remove its output.

Nothing old left:

- [x] `git grep -nE "apps[./]backend([^-]|$)" -- . ":!tasks"` finds nothing.
- [x] `git grep -n "streamlit run" -- . ":!tasks"` finds only `python -m streamlit run`.
- [x] The folders `src`, `config`, `scripts`, `tests`, `examples`, `notebooks` and `apps/backend` no longer exist, and the root has no `requirements*.txt`, `setup.py`, `pytest.ini` or `ruff.toml`.
- [x] `git status --short` lists no environment, build output or data.

For the reviewer, not the coder: with Ollama, a document added in Streamlit before the move is still found by both apps after it, and `run_eval.py --domain legal --configs basic --limit 1` records `data/samples/...` paths as before.

## Status

`done`

## Outcome

The Python code runs from `apps/backend-py/` with an identical `.venv`, and both apps use the same `data/` and `models/` as before. The review fixed six findings; the important one was four scripts that no longer started. See `review.md`.

Also fixed, at James's request: Chroma failed when several Streamlit tabs opened it at the same moment.
