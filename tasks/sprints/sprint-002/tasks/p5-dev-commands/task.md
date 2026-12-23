# Task: Start, build and ship the web app with one command

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

`make dev` or `pnpm dev` starts the API and the page together, and code changes show up without a restart. `./run.sh` starts the finished app, CI checks the frontend, and the Docker image contains the web app.

| Command | Result |
| --- | --- |
| `./run.sh` | Repairs the environment, builds the page if it changed, serves the app on `http://127.0.0.1:8404` |
| `make dev`, `pnpm dev`, `./run.sh --dev` | Same repairs, then API on 8404 and the live page on `http://127.0.0.1:8405` |
| `make streamlit`, `./run.sh --streamlit` | The Streamlit app, as `./run.sh` starts it today |
| `./run.sh --check` | Repairs and checks only, starts nothing |
| `docker compose up` | The web app on `http://127.0.0.1:8404` |

## Constraints & Context

- Read `AGENTS.md`, `docs/architecture.md`, `docs/web_api.md`, then this file.
- **No copies of the repo or of `.venv`**, and no worktrees. Test in this folder and use git to go back.
- Do not change `src/`, the page's components or `lib/`. No new dependencies.
- Never read or print `.env`. Do not move, change or delete anything in `data/` or `models/`.
- Stop only processes you started, by process id. Do not stop Ollama, MLflow or other containers.
- `run.sh` is already over 200 lines, so move new parts to their own scripts (for example `apps/frontend-ts/scripts/`). No new top-level folders.

### Facts measured by the planner (Next 16.5.3; no need to repeat the research)

1. Next forwards `/api` with `rewrites`, which a static export does not support. A config function that checks `PHASE_DEVELOPMENT_SERVER` from `next/constants` keeps both working.
2. With the default settings the forwarded answer is compressed and arrives in **one piece at the end**. With `compress: false` it arrives token by token (9 pieces over 2.1 s), and Stop reaches the API (`busy` returns to `false`).
3. The forwarding gives up after 30 s of silence by default. A slow model can be silent for longer. `experimental: { proxyTimeout: 600_000 }` got through 36 s.
4. **`next dev` and `next build` contact `registry.npmjs.org`, even with telemetry off.** This breaks the rule in `AGENTS.md` that no request may leave the machine. In `next dev` it stopped with all three of these: `agentRules: false` and `experimental: { agentUpgrade: false }` in the config, and `npm_config_registry=http://127.0.0.1:9/` in the environment of Next (set in `scripts/next.mjs`, after pnpm has set its own value). `agentRules: false` also stops Next from writing an `AGENTS.md` into `apps/frontend-ts/`. For `next build` the fix is not tested yet.
5. `scripts/next.mjs` uses `spawnSync`. If it is stopped with a signal, the real Next process keeps running and holds the port.
6. Uvicorn waits for open answers before it reloads. `timeout_graceful_shutdown=2` fixes that. Reload needs an app factory given as text (`"module:function"`, `factory=True`). `watchfiles` is already installed through `chromadb`.
7. A container reaches Ollama on the host at `http://host.docker.internal:11434` with `extra_hosts: ["host.docker.internal:host-gateway"]`. `OLLAMA_HOST` in the environment already overrides the config.
8. The `docker run ... || true` step in `ci.yml` cannot fail, and Buildx does not load the image without `load: true`, so CI has never tested the image.

## Design

**API (`apps/backend-py/api/`)**
- `python -m api` stays as it is. `--dev` adds reload for `api/`, `src/` and `config/` (Python and YAML files) and accepts the live page's origin. `--container` listens on `0.0.0.0`; nothing else may, and the check on `web.host` in the config stays. The two options exclude each other.
- The live page uses `WEB_PORT + 1`. Replace the unused `dev_origin` setting with a value that only `--dev` sets, for both `127.0.0.1` and `localhost`. Remove `dev_origin` from the config file and update `docs/web_api.md`.

**Frontend**
- `next.config.ts`: development gets the forwarding and facts 2 and 3; the build keeps `output: "export"`; both get fact 4. The API address comes from `WEB_PORT`, default 8404.
- `scripts/next.mjs`: fact 4, and pass stop signals on to Next (fact 5).
- `package.json`: `dev` calls `../../run.sh --dev`; a separate script starts only the page, on `127.0.0.1`. Add `"packageManager": "pnpm@10.28.0"`, so CI and Docker use the same version.

**`run.sh`**
- Same environment checks as today for every mode. Unknown options stop with a usage text.
- Frontend packages: run `pnpm install --frozen-lockfile` when `node_modules` is missing or `node_modules/.pnpm/lock.yaml` differs from `pnpm-lock.yaml`. If Next still does not start (`next --version`), install once more with `--force`. With nothing to repair, do not use the network.
- Build: compare a hash of everything the build uses (sources, config files, lockfile; not tests) with the hash of the last successful build. Build only if it differs or `out/index.html` is missing. A failed or interrupted build must not count as done.
- Without Node or pnpm: if a built page exists, warn and serve it. Otherwise stop and say what to install. `--dev` always needs them. `--streamlit` never does.
- A port that is already in use stops the start with a clear message that names the port and `WEB_PORT`. Streamlit keeps its port search.
- `--dev`: when one of the two servers stops, or on Ctrl+C, both stop. No process may be left on 8404 or 8405.
- `--check` also checks the frontend packages, but does not build.

**CI and `make`**
- `ci.yml`: a `frontend` job on Ubuntu with Node 24 and the pinned pnpm: install, lint, typecheck, test, build. The Docker job waits for it too.
- Docker job: `load: true`, then start the image and wait until its health check passes; print the log and fail otherwise.
- `make check` runs the Python checks and the same frontend checks; `make test` runs both sets of unit tests. `scripts/check.py` stays Python only.

**Docker**
- `dockerfile`: a first stage from `node:24-slim` builds the page. The final image gets only `out/`, not Node or `node_modules`. It starts `python -m api --container` and its health check asks `/api/health`.
- `docker-compose.yaml`: service `rag-404` is published as `127.0.0.1:${WEB_PORT:-8404}:${WEB_PORT:-8404}`, with `WEB_PORT` passed in and fact 7. Write the Ollama address out: Compose reads the root `.env`, where `OLLAMA_HOST` points to `localhost`. Streamlit becomes a second service with the same image under the profile `streamlit`, published on `127.0.0.1:8501` only.
- `.dockerignore`: also `.next`, `out` and `test-results` of the frontend.

**Docs** (rule 16): `AGENTS.md` Commands, Env and Layout; `README.md` quick start and Docker; `docs/setup_guide.md`; `docs/module5_desktop_app.md`; `docs/web_api.md`; the Docker part of `docs/privacy.md`; one lesson each in `docs/lessons.md` for facts 2 and 4. Until `p5-web-documents`, documents are added in Streamlit; say so in the README. Name Node 24 and pnpm as requirements.

## Acceptance Criteria

Write tests first where a test is possible.

- [x] Unit tests: `--dev` accepts both live page origins and refuses others; without `--dev` they are refused; `--container` listens on `0.0.0.0`; a config with `host: 0.0.0.0` is still refused
- [x] Unit test for `next.config.ts`: development has the forwarding, no compression and the long time limit; the build has `output: "export"` and no forwarding; both have the update checks off
- [x] Through 8405, an answer arrives in several pieces, and after Stop `GET /api/status` shows `busy: false`
- [x] With every connection of Node logged, `pnpm build` and `make dev` with the page open in a browser connect only to this machine. Record the method and output in `notes.md`
- [x] A changed text in a page component appears without a manual reload. A changed Python file restarts the API, also while an answer is streaming. Both test changes are reverted
- [x] After Ctrl+C, after a stop signal to `run.sh`, and after one of the servers dies, nothing listens on 8404 and 8405
- [x] `./run.sh` twice: the first builds, the second does not. A changed component causes a build again; a changed test does not
- [x] After `node_modules` is renamed, `./run.sh --check` restores it; the renamed folder is then deleted
- [x] A port in use, an unknown option, and missing `pnpm` (with and without a built page) each behave as designed
- [x] `make streamlit` shows the app in a browser without an error message; a healthy `/_stcore/health` alone is not proof
- [x] The image builds and the container becomes healthy; the page opens on 8404, a question is answered through Ollama on the host, and `docker compose port rag-404 8404` shows `127.0.0.1`. The image has no `.env`, `.venv` or `node_modules`. Remove the container and image afterwards
- [x] `make check` and `pnpm e2e` exit 0; `docker compose config` and both workflow files parse
- [x] Every command changed in the docs was run as written, in the folder its label names

## Plan

1. API options with tests.
2. Next config, `next.mjs`, `package.json`; check streaming, Stop and the connection log.
3. Frontend repair and build script, then `run.sh` and `Makefile`.
4. CI and Docker.
5. Docs, then all criteria again on the final code.

If something does not work as described here, stop and write it in `handoff.md` instead of changing the design. If you run short of context, finish a step, write `handoff.md` with what is left, and stop.

## Status

`done`

## Outcome

`./run.sh`, `make dev`, `pnpm dev`, `make streamlit` and `docker compose up` all start what the table says. The review fixed one bug: a port given on the command line was ignored when `.env` sets one. See `review.md`.

Also fixed, at James's request: loading the embedding model or the reranker contacted `huggingface.co`.
