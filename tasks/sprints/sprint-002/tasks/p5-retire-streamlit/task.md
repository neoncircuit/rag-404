# Task: Remove the Streamlit app

**Sprint:** `sprint-002`
**Created:** 2026-12-24

## Goal

The web page is the only user interface. The Streamlit app, its dependency, launch options, container service and docs are gone, and nothing a user needs is lost.

## Constraints & Context

- Planned, built and reviewed in one Claude Code session at the request of James.
- Removed on purpose: the evaluation panel (`docs/web_api.md`, ground rule 7).
- Task history (`tasks/sprints/`, `tasks/done/`) is not rewritten.
- `.env` is not read or changed. An old `STREAMLIT_PORT` line in it has no effect.

### Feature checklist, read from `src/app/`

| Streamlit | Page |
| --- | --- |
| Chat with streaming, history, Clear Conversation | Yes, also Stop and Ask again |
| Sources with page, score, text and OCR mark | `SourceList.tsx` |
| Layer 4 warning, notes, "check did not run" | `Answer.tsx`; the API turns "did not run" into a warning |
| Domain and its disclaimer | `DomainSelect.tsx`, `Disclaimer.tsx` |
| Upload of several files, chunks per file | `Documents.tsx`, `ChosenFiles.tsx` |
| Preview with characters, pages, quality and OCR hint | `ChosenFiles.tsx`; the hint is part of the quality message |
| List, delete, Clear All | `StoredDocuments.tsx` |
| Summary with progress | `StoredDocuments.tsx`, `Answer.tsx` |
| Collections: open, create | `Collections.tsx`, also delete |
| Model choice | `ModelChoice.tsx` |
| Temperature, Max Tokens, Retrieved Chunks, Min Confidence | `Settings.tsx` |
| Free RAM and VRAM, number of chunks | `Settings.tsx`, `StatusLine.tsx` |
| Error when Ollama is not running at the start | **Missing:** the page says "Model is loading…" for ever. Fixed here |
| CPU load, only without a GPU | Dropped: it helps with no decision |
| Seconds per added file | Dropped, for the same reason |
| Headings and lists in answers are formatted | Dropped on purpose in `p5-web-chat`: model text is not trusted, only bold is shown |
| Evaluation panel | Dropped on purpose |

### Facts

1. `httptools` is installed only through Streamlit. uvicorn uses it when present, else `h11`. A fresh install will use `h11`, so the app must be tested with it.
2. `run.sh` installs the requirements when Streamlit is missing, and `repair_deps.py` checks Streamlit but neither `fastapi` nor `uvicorn`.
3. `README.md` says a built page starts without Node; that stays true.

## Acceptance Criteria

- [x] Unit test: with Ollama down at the start, the page says so; a llama.cpp model that is loading still says "Model is loading…"
- [x] Unit test: `repair_deps.py` checks `fastapi` and `uvicorn`
- [x] `src/app/` and `examples/streamlit_launcher.py` are gone; behaviour their tests covered is tested elsewhere or gone with them
- [x] `git grep -i streamlit` finds only history: `tasks/`, one lesson, and the note in module 5 that it was replaced
- [x] `./run.sh --streamlit` and `make streamlit` fail with a clear message; `./run.sh --check`, `./run.sh` and `./run.sh --dev` work
- [x] The full Python tests, the browser tests and a real question pass with every package that only Streamlit brings blocked
- [x] `docker compose config` is valid and has one service
- [x] `make check` and `pnpm e2e` exit 0

## Status

`done`

## Outcome

The web page is the only user interface. See `handoff.md` and `review.md`.
