# Handoff: p5-retire-streamlit

## What changed

- Removed: `src/app/`, `examples/streamlit_launcher.py`, the `streamlit` requirement, `./run.sh --streamlit`, `make streamlit`, the `streamlit` Compose service, `STREAMLIT_PORT` in `.env.example`
- Page: says "The language model is not reachable" when Ollama is down at the start
- `run.sh` and `repair_deps.py` check `fastapi` and `uvicorn` instead of Streamlit
- Docs: module 5 rewritten for the web app; the others corrected; three outdated lessons removed, one added
- No new dependencies

## Checks run

Rows 1 to 6 ran with every Streamlit-only package hidden.

| Check | Result |
| --- | --- |
| `python apps/backend-py/scripts/check.py` | exit 0, 766 passed |
| `pnpm lint`, `typecheck`, `test`, `build` | exit 0, 203 passed |
| `pnpm e2e` | 15 passed |
| `./run.sh --check` | exit 0 |
| `./run.sh` and `./run.sh --dev` on spare ports | page and API answer, both stop cleanly |
| Real question, `qwen2.5:7b`, temporary store, `h11` | right answer with sources; an unrelated question was refused |
| Page with Ollama unreachable, in Chromium | shows the new message, no console error |
| `./run.sh --streamlit`, `make streamlit` | exit 2 with a message |
| `docker compose config` | valid, one service |

`make check` was run as its parts, not as one command.

## Not run

- The Docker image was not built
- A fresh virtual environment; CI makes one on every push
