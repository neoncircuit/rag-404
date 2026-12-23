# Review

**Date:** 2026-12-23
**Verdict:** `PASS`

The code follows the design in `task.md`. The review found one bug, and one older problem, and fixed both in the same diff, as agreed with James for this project.

## Findings

| # | Severity | Location | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Warning | `run.sh` | `WEB_PORT=9000 ./run.sh` was ignored when `.env` also sets `WEB_PORT`, as a copy of `.env.example` does. The "port in use" message tells the user to set exactly this value | A port given on the command line wins over `.env` |
| 2 | Warning | `config/__init__.py`, `src/rag/reranker.py` | Hard rule 1, older than this task: loading the embedding model contacted `huggingface.co` once a day (seen by the coder), and the reranker did so at every load. Fixed here at James's request, outside the task's scope | Usage reporting off; the reranker loads from disk first. `tests/test_offline_models.py` covers both |

## Residual risk

- The new CI jobs only run on GitHub. The image is about 8 GB, so loading it for the health check may run out of disk space there.
- The connection log of `pnpm build` and `make dev` was not repeated. The planner measured the same settings for `next dev`; for the build there is only the coder's log.
- `scripts/dev.mjs`, `frontend.mjs` and `frontend-env.sh` have no automated tests. They were tested by running them.
- `pnpm dev:page`, started on its own, always uses 8405, also when `WEB_PORT` is different.
- Not tried on macOS or Windows.

## Verification run

```text
check.py                              exit 0 (format, lint, unit tests)
frontend lint, typecheck, build       exit 0
frontend unit tests, browser tests    59 passed, 4 passed
make dev in a terminal, no built page starts; live update without reload on localhost and 127.0.0.1
Ctrl+C / stop signal / page killed    both servers stop, ports free (Ctrl+C: 0.6 s)
answer through the live page          9 pieces over 2 s; Stop gives busy: false; 36 s of silence is fine
Python change                         API restarted after 4 s
./run.sh after a plain pnpm build     builds; the build check after that does not
port in use, unknown option           clear message, exit 1 and 2
./run.sh --streamlit in a browser     no errors
docker compose, both services         healthy, pages open, 127.0.0.1 only
image                                 no .env, .venv, node_modules or Node
question in the container             answered by qwen2.5:7b on the host, 51 tokens
```

From the coder's notes, not repeated: restoring a renamed `node_modules`, starting without `pnpm`, a reload during a running answer, and a component change against a test change for the build.

After fix 2: `check.py` exits 0 with 650 passed. With an empty Hugging Face cache, the web API (including a question) and Streamlit connected only to Ollama on `127.0.0.1`. With an empty model folder, the reranker still tries to download (tested with the network blocked). The Docker image was not rebuilt after this fix.

The container and image were removed again.
