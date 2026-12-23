# Handoff: p5-dev-commands

**Role:** Coder
**Status:** Implementation and local verification complete; waiting for reviewer.

## What changed

- **API options** (`apps/backend-py/api/`, `config/model_config.yaml`)
  - `python -m api` unchanged; `--dev` starts reload for `api/`, `src/`, `config/` (Python and YAML) with `timeout_graceful_shutdown=2` and accepts the live-page origins on `WEB_PORT + 1` for both `127.0.0.1` and `localhost`; `--container` listens on `0.0.0.0`; the two options are mutually exclusive through argparse and settings validation.
  - Replaced `dev_origin` with `WebSettings.dev`; removed `dev_origin` from `model_config.yaml`; config `host: 0.0.0.0` is still refused.
  - Tests updated/added in `tests/test_api_requests.py` and `tests/test_api_services.py`.
- **Frontend config and wrappers** (`apps/frontend-ts/`)
  - `next.config.ts`: development has `/api` rewrites, `compress: false`, `proxyTimeout: 600_000`, `agentRules: false`, `agentUpgrade: false`; build has `output: "export"` and the same offline flags.
  - `scripts/next.mjs`: signal forwarding and `npm_config_registry=http://127.0.0.1:9/`.
  - `package.json`: `dev` -> `../../run.sh --dev`; `dev:page` starts only page on `127.0.0.1`; `"packageManager": "pnpm@10.28.0"`.
  - Added `tests/next-config.test.ts`.
- **Launcher and dev tooling** (`run.sh`, `Makefile`, `apps/frontend-ts/scripts/`)
  - Rewritten `run.sh`: modes `web`, `--dev`, `--streamlit`, `--check`, `--help`, unknown-option exit 2; same environment checks; port-in-use messages name port and `WEB_PORT`; Streamlit keeps port search.
  - `scripts/frontend-env.sh`: port checks, missing Node/pnpm behavior, package check/build dispatch.
  - `scripts/frontend.mjs`: lockfile check + `next --version` check, one `--force` reinstall retry, build-input hash (sources/config/lockfile/next wrapper, not tests), builds only when stale or `out/index.html` missing, writes `out/.build-hash` after successful build.
  - `scripts/dev.mjs`: starts API and live page in separate process groups, forwards signals, stops both when either exits.
  - `Makefile`: `dev` -> `./run.sh --dev`, `streamlit` -> `./run.sh --streamlit`, `check` runs Python check + frontend lint/typecheck/test/build, `test` runs Python + frontend unit tests.
- **CI and Docker**
  - `.github/workflows/ci.yml`: new `frontend` job (Node 24, pnpm 10.28.0, install/lint/typecheck/test/build); Docker job `needs: [test, frontend]`, `load: true`, starts image with loopback port, waits for healthy, prints logs and fails otherwise.
  - `dockerfile`: Node 24 stage builds `out/`; Python 3.11 image copies only `out/`, starts `python -m api --container`; healthcheck asks `/api/health` on `WEB_PORT` (default 8404).
  - `docker-compose.yaml`: `rag-404` service on `127.0.0.1:${WEB_PORT:-8404}:${WEB_PORT:-8404}`, `WEB_PORT`, `OLLAMA_HOST=http://host.docker.internal:11434`, `extra_hosts`; Streamlit service under `streamlit` profile on `127.0.0.1:8501` with a Streamlit healthcheck override (`http://127.0.0.1:8501/_stcore/health`).
  - `.dockerignore`: added `.env` glob, frontend `.next`, `out`, `test-results`, Playwright report, `*.tsbuildinfo`.
- **Docs**
  - Updated `AGENTS.md` (Commands/Env/Layout), `README.md`, `docs/setup_guide.md`, `docs/module5_desktop_app.md`, `docs/web_api.md`, `docs/privacy.md`, `docs/lessons.md`.
- **Task files**
  - `tasks/active/p5-dev-commands/notes.md` has measurements and log references.

## Verification (all run locally on final code)

- `make check`: exit 0 — Python format/lint + `647 passed, 14 deselected`; frontend eslint/typecheck + `59 passed` (7 files) + static build.
- `make test`: exit 0 — Python `647 passed` and frontend `59 passed`.
- `pnpm e2e` in `apps/frontend-ts` with `PYTHON="$PWD/../backend-py/.venv/bin/python"`: exit 0 — 4 tests passed.
- Both workflow YAML files and `docker compose config` / `docker compose --profile streamlit config` parse.
- All changed commands in the docs were run as written and in the labeled folder: `./run.sh`, `./run.sh --dev`, `./run.sh --streamlit`, `./run.sh --check`, `make dev`, `make test`, `make streamlit`, `make check`, `pnpm dev` (in `apps/frontend-ts`), `docker compose up`, `docker compose --profile streamlit up`; pages opened in Chromium for web/dev/Streamlit/Compose runs. Details and logs are in `notes.md`.
- Acceptance evidence:
  - API origin/container tests and `next.config.ts` unit tests pass in `tests/test_api_requests.py`, `tests/test_api_services.py`, `tests/next-config.test.ts`.
  - Through 8405: 51 token events over 3–982 ms; Stop clicked and `/api/status` returned `busy: false`.
  - Node connections logged with `strace -f -e trace=connect`: `pnpm build` had only one `AF_INET` connect to `127.0.0.1`; `make dev` with page open/chat/reload had only `127.0.0.1` for all 39 `AF_INET` connects (12 `AF_UNIX`). Method/output in `notes.md`.
  - HMR component text appeared with no navigation; touching `api/__init__.py` reloaded the API mid-stream to a new PID and the old stream closed; both edits reverted.
  - Ctrl+C (`./run.sh --dev`), SIGTERM (`run.sh --dev`), and killing one server under `pnpm dev` left nothing on 8404/8405.
  - `./run.sh` twice: first built, second up to date; component change rebuilt; test-only change did not; edits reverted.
  - Renamed `node_modules` was restored by `./run.sh --check`; renamed folder deleted.
  - Port-in-use (web and dev), `--bogus`, missing `pnpm` with/without built page behaved as designed; `./run.sh --streamlit` also worked with no Node/pnpm on PATH.
  - `make streamlit` displayed `RAG-404: Offline Document Q&A` in Chromium with no error alerts.
  - Image built; container healthy; page opened on 8404; `docker compose port rag-404 8404` showed `127.0.0.1:8404`; image had no `.env`, `.venv`, `node_modules` or `.next`. A question was answered through host Ollama using the same image via `docker run` with a temporary Chroma mount (the workspace store has 0 chunks, so plain Compose returned the expected refusal while showing Ollama reachable). Containers and `rag-404:local` image were removed afterwards.

## Deviations / residual risks

- **Compose Streamlit healthcheck override:** added because the image healthcheck checks 8404 `/api/health`, which made the Streamlit service report unhealthy even though it served 8501 correctly. The override checks Streamlit's `/_stcore/health`; both Compose services now report healthy.
- **Container cold-start Hugging Face request (out of task scope, observed during Docker verification):** the first embedding-model load in a fresh container logs `GET https://huggingface.co/api/agent-harnesses` (HTTP 200 in this environment, handled by `huggingface_hub`'s `_detect_agent.py`; host has `~/.cache/huggingface/.agent_harnesses.json`, container cache starts empty). This is pre-existing dependency behavior, not changed here; it should be evaluated separately against hard rule 1 for containers (for example `HF_HUB_OFFLINE=1`) rather than changed silently in this task.
- **GitHub Actions not executed here:** workflows were parsed locally and `make check` mirrors the frontend/Python jobs; the actual CI runners were not run.
- No commit created; task status/ticks were not changed.
