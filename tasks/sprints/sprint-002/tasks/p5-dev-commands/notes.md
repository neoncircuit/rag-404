# Scratchpad & Notes

Disposable working memory for this task. Anything permanent belongs to
`task.md`, `docs/`, or the sprint retrospective — not here.

## Environment

- Node `v24.22.3`, pnpm `10.28.0`, Python `3.10.12` (`apps/backend-py/.venv`), Ollama `0.32.5` with `qwen2.5:7b`, Docker `29.10.1` / Compose `v5.8.1`.
- Browser checks used Playwright Chromium through `apps/frontend-ts/package.json` (`@playwright/test`) with scripts under `/tmp/opencode/`. Logs are under `/tmp/opencode/`.
- Tests that needed a non-empty vector store used a temporary Chroma store at `/tmp/opencode/container-data/embeddings/chroma` (one chunk) and a `sitecustomize.py` hook under `/tmp/opencode/testhooks/` so the real `data/` was not changed. `./run.sh --dev` and `pnpm dev` used the real workspace as written.
- Temporary edits to `components/QuestionBox.tsx`, `tests/api.test.ts`, and `api/__init__.py` were reverted; `git diff` on those paths is empty (only the intended new `tests/next-config.test.ts` is untracked).

## Observations

### Unit, static and lint checks

- `make check`: exit 0 — Python format/lint, `647 passed, 14 deselected`, frontend `7` test files / `59` tests, eslint, typecheck, static Next build.
- `make test`: exit 0 — `647 passed, 14 deselected`, frontend `7` test files / `59` tests.
- `python3 -c yaml.safe_load` on `.github/workflows/ci.yml` and `.github/workflows/release.yml`: both parse; jobs `['lint', 'test', 'frontend', 'build']` and `['release', 'docker']`.
- `docker compose config` and `docker compose --profile streamlit config`: both exit 0.
- `pnpm e2e` (in `apps/frontend-ts`, `PYTHON="$PWD/../backend-py/.venv/bin/python"`): exit 0 — 4 tests passed (`shows an answer with its source, and the icon exists`; `shows text while it is written, and Stop frees the server`; `answers 12 questions in a row`; `shows markup from the model as text`), 7.2 s; run after the final `make check` static build.

### `./run.sh` (web app on 8404)

- Removed `apps/frontend-ts/out` and ran `./run.sh` in the background: log showed `No frontend build found; building...`, Next static build, `Frontend build ready`, `Launching the web app at http://127.0.0.1:8404`; `/api/health` ready after ~26 s.
- Playwright opened `http://127.0.0.1:8404`: status 200, title `RAG-404`, no console/page errors, no requests outside localhost; body `RAG-404 New chat Domain General Legal Medical Model is loading… Question 0 of 1000 characters Send`.
- Second `./run.sh`: log showed `Frontend build is up to date.`, ready after ~20 s; page opened again with the same result.
- Build hash sensitivity:
  - Temporary label change in `apps/frontend-ts/components/QuestionBox.tsx`: `./run.sh` logged `Frontend changed; rebuilding...` then launched.
  - Temporary comment change in `apps/frontend-ts/tests/api.test.ts`: `./run.sh` logged `Frontend build is up to date.` (tests are not build inputs).
  - Both edits reverted.
- Missing `pnpm` (PATH with node symlink + system paths only):
  - With built page: `./run.sh` logged `[WARN] Node or pnpm is missing. Serving the existing built page; install Node 24 and pnpm to rebuild it.`, launched and the page opened in Playwright (status 200, no errors/outside requests).
  - Without built page (moved `out` away temporarily): exit 1 with `[ERROR] The web page is not built and Node 24 or pnpm is missing. Install Node 24 and pnpm, then run ./run.sh again.`; `out` restored afterwards.
- Port in use (temporary Python listener on 127.0.0.1:8404):
  - `./run.sh`: exit 1, `[ERROR] Port 8404 is already in use (WEB_PORT). Set WEB_PORT to a free port or stop the server on 8404.`
  - `./run.sh --dev`: exit 1, `[ERROR] Port 8404 is already in use (API, WEB_PORT). Set WEB_PORT to a free port or stop the server on 8404.`
  - `./run.sh --bogus`: exit 2, `Unknown option: --bogus` and usage.
- `node_modules` renamed to `node_modules.renamed`: `./run.sh --check` logged `Installing frontend packages...`, `Frontend packages work`, no build step, exit 0; `node_modules` restored; renamed folder deleted afterwards (confirmed gone).
- `./run.sh --check` normal run: exit 0, `Environment check complete. Ready to launch on http://127.0.0.1:8404`; no frontend build step.

### Development commands, streaming and reload

- `./run.sh --dev`: API on 8404 + live page on 8405 up after ~25 s; Playwright opened `http://127.0.0.1:8405` (status 200, no errors/outside requests).
  - SIGINT (Ctrl+C) to the process group: `run.sh` exited, graceful API shutdown in the log, no `dev.mjs`/`next.mjs`/`python -m api` processes, ports 8404 and 8405 free.
  - SIGTERM to `run.sh` PID: same clean exit, no processes, ports free.
- `pnpm dev` (inside `apps/frontend-ts`): both servers up after ~22 s; Playwright opened 8405 (status 200, no errors/outside requests). Killing the API server child (`kill -TERM 100007`) logged `api server stopped (0); stopping the other one.`; `pnpm dev` exited, no dev processes, 8404 and 8405 free.
- Final plain `make dev` (no environment hooks): both servers up after ~22 s; Playwright opened 8405 (status 200, no errors/outside requests); SIGINT to the process group exited cleanly, no server processes, 8404 and 8405 free.
- `make dev` (with the temporary 1-chunk Chroma hook; the command itself was `make dev`):
  - Through 8405, `POST /api/chat` returned HTTP 200 and `51` `event: token` events, first at `3 ms`, last at `982 ms` (spread over ~1 s), `event: done` seen.
  - Browser asked the question, saw the answer grow (`127` then `147` characters), clicked Stop; article showed `Stopped. This answer is incomplete.`; later `GET /api/status` through 8405 had `"busy": false`; page errors `[]`, outside requests `[]`.
  - HMR: temporary text change in `QuestionBox.tsx` appeared without a manual reload (`navigationsBefore: 2`, `navigationsAfter: 2`, outside requests `[]`); reverted.
  - Python reload: touched `api/__init__.py` while a stream was open; log showed `WatchFiles detected changes in 'api/__init__.py'. Reloading...`, old process `98651` stopped, new process `99303` started (~10.6 s after touch), startup complete + model loaded; the old stream closed with `TypeError: terminated` after `116` tokens. Restoring the file triggered another reload to process `99319` and startup completed. File restored.
  - SIGINT to `make dev` process group: no dev processes left, 8404 and 8405 free.

### Node connection logging (`strace`)

- Method (`pnpm build`, inside `apps/frontend-ts`):
  `strace -f -e trace=connect -o /tmp/opencode/pnpm-build-connect.log pnpm build`
  - 162 connect lines logged; the only `AF_INET` connect was one to `127.0.0.1:39183` (`EINPROGRESS`); no outside address was logged.
- Method (`make dev` with page open in browser, chat/Stop and reload checks above):
  `strace -f -e trace=connect -o /tmp/opencode/make-dev-connect.log make dev`
  - 616 connect lines logged; socket families: `39 AF_INET`, `12 AF_UNIX`; every `AF_INET` address was `127.0.0.1` (counts: `39 inet_addr("127.0.0.1")`). No non-loopback address in the log.

### Streamlit

- `./run.sh --streamlit`: `Available port: 8501`, launched; Playwright opened `http://localhost:8501` and saw `RAG-404: Offline Document Q&A` with sidebar settings, no error alerts, no console/page errors, no outside requests.
- `make streamlit`: same page opened, no error alerts, no console/page errors, no outside requests.
- `./run.sh --streamlit` with PATH containing no node or pnpm: still launched on 8501; Playwright saw the same page with no errors/outside requests.
- Logs showed a cold-start embedding model load; Streamlit app rendered fully.

### Docker

- `docker compose build rag-404`: exit 0; image `rag-404:local` built (~8.19 GB shown by `docker images`).
- Image inspection (`docker run --rm --entrypoint sh rag-404:local`):
  - `out/index.html present`; `/app/.env`, `/app/apps/backend-py/.env`, `/app/apps/backend-py/.venv`, `/app/apps/frontend-ts/node_modules`, `/app/apps/frontend-ts/.next` all absent.
- `docker compose up`: container became healthy; `docker compose port rag-404 8404` -> `127.0.0.1:8404`; Playwright opened `http://127.0.0.1:8404` (status 200, no errors/outside requests); `/api/status` showed Ollama reachable through `host.docker.internal` and `chunks: 0`; asking a question returned the normal refusal due to the workspace's empty store.
- Actual model answer through host Ollama: ran the same image with `docker run --rm -d --name rag-answer-test -p 127.0.0.1:8404:8404 --add-host host.docker.internal:host-gateway -e OLLAMA_HOST=http://host.docker.internal:11434 -v "$PWD/models:/app/models:ro" -v /tmp/opencode/container-data:/app/data rag-404:local` (isolated temp data, 1 chunk). Container healthy, page opened; browser question was answered: `The plaintiff in Pang Koi Fa v Lim Djoe Phing was Mdm Pang Koi Fa. She was the mother of the deceased, Lim Djoe Phing, and brought the negligence claim after her son died following medical treatment [1].` with source `[1] test.txt · page 1 · score 0.90`; `docker port` showed `127.0.0.1:8404`. Container removed afterwards.
- Final plain `docker compose up` after the compose edit: healthy after 4 checks; `docker compose port rag-404 8404` -> `127.0.0.1:8404`; Playwright opened 8404 (status 200, no errors/outside requests); stopped with Ctrl+C to the process group and `docker compose down --remove-orphans`. Image removed afterwards: `docker image rm rag-404:local` untagged/deleted it (`image rm exit=0`); no `rag-404`/`rag-answer-test` containers remain.
- `docker compose --profile streamlit up` (after adding a Streamlit healthcheck override in `docker-compose.yaml`): both `rag-404` and `streamlit` became `healthy`; Playwright opened 8404 and `http://localhost:8501`; Streamlit showed `RAG-404: Offline Document Q&A` with no error alerts; ports `127.0.0.1:8404` and `127.0.0.1:8501` only. Before the override, the Streamlit container inherited the image healthcheck for `/api/health` on 8404 and was marked unhealthy while serving 8501 correctly; the compose override checks `http://127.0.0.1:8501/_stcore/health`.
- Docker observation (outside this task's Node connection criterion): on a fresh container's first embedding-model load, `huggingface_hub` logged `GET https://huggingface.co/api/agent-harnesses` (HTTP 200 here) in both the `rag-404` and `streamlit` containers. The host has `~/.cache/huggingface/.agent_harnesses.json`, so it did not appear in host logs. `huggingface_hub`'s `_detect_agent.py` does this refresh on first detection (cache TTL 24 h, 3 s timeout, errors swallowed). This is pre-existing dependency behavior, not changed by this task; noted in `handoff.md` as residual risk for the offline invariant in containers.

## Attempted Approaches

- Keeping all frontend shell logic inside `run.sh` would have grown a file already over 200 lines (245 before, 235 after); extracted port/package/build checks to `apps/frontend-ts/scripts/frontend-env.sh` and build/package logic to `frontend.mjs` per task/rule 13.
- Tested the container question twice: plain `docker compose up` against the workspace `data/` (empty collection, so expected refusal) and the same image via `docker run` with a temporary data mount to get a real model answer without touching `data/`.

## Blockers / Questions

- No blockers for the task acceptance criteria.
- Residual observation for planner/human: container fresh-start `huggingface_hub` agent-harness registry fetch (above) — decide separately whether to set `HF_HUB_OFFLINE=1` or similar outside this task's scope.

## References

- Logs: `/tmp/opencode/run-default-{1,2}.log`, `run-build-{component,test}.log`, `check-restore.log`, `missing-pnpm-{with,no}-page.log`, `port-{web,dev}.log`, `run-dev*.log`, `pnpm-dev.log`, `run-make-dev.log`, `make-dev-connect.log`, `pnpm-build-connect.log`, `run-streamlit*.log`, `make-streamlit.log`, `docker-build.log`, `compose-*.log`, `make-check-final.log`, `make-test-final.log`, `pnpm-e2e-final.log`.
- Playwright helper scripts: `/tmp/opencode/{check_page,check_streamlit,dev_chat,hmr_test,python_reload_test,ask_once}.mjs`.
- Temporary test data/hooks: `/tmp/opencode/container-data/`, `/tmp/opencode/testhooks/`.
