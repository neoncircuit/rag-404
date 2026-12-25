# Handoff: Compare mode

## What changed

- `POST /api/compare` and `POST /api/compare/documents` (`api/compare.py`), second pipeline (`api/pipelines.py`), `compare` in `GET /api/status`.
- `RAGPipeline` accepts a loaded re-ranker (730 lines, limit 732). `ChromaVectorStore.document_strategies()`.
- Page: `components/Compare.tsx`, `lib/use-compare.ts`. The question box has a unique id, because there are two now. While one view answers, the other one waits.
- `./run.sh --demo` stores the article again in `demo-full` and asks once with `full`. Its steps moved to `scripts/demo_steps.py`.
- Docs: web API, architecture, setup guide, README, AGENTS.md, demo script (step 5).

No new dependency. `POST /api/chat` and the way answers are found did not change.

## Checked

| Check | Result |
|---|---|
| `make check` | exit 0, 1039 Python and 215 page tests |
| `pnpm build`, `pnpm e2e` | exit 0, 17 browser tests |
| `./run.sh --demo` on a temporary store, `qwen2.5:7b` | ready, 118 and 77 chunks; a second start too |
| Three proximities, 30 times each setup (counted) | 60 of 60 right, 20 of them without a network |
| Question 1, 20 times each setup (counted) | 40 of 40 right |
| Order to ignore the sources, 10 times each setup | 20 of 20 refused |
| Income tax question | every answer that was read says it is not in the context |
| Open `default`, return to `demo`, delete `demo-full` | view offered only with the copy |
| Files in `data/embeddings/` | unchanged by the trials |

Time for four questions in turn, 8 rounds: median 2.2 s for `basic` and 4.6 s for `full`. Not an evaluation run, so it is not in the docs.

## Not run

- llama.cpp and Docker for real. Wi-Fi off in Windows.
- A switch of the model between the two answers of one comparison (the page blocks it).

## Known limits

- A document deleted in `demo` stays in `demo-full` until that collection is deleted. The setup guide says so.
- The first question after a pause is slower, so `basic` can look almost as slow as `full` then.
- `api/services.py` has 202 lines.
