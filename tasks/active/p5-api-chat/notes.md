# Scratchpad & Notes

## Observations

- Test-first failure was `ModuleNotFoundError: apps` before implementation.
- Added local FastAPI chat/status package with plain-ASGI origin guard and one-job lock.
- Streaming runs in a worker thread and bridges SSE events through an asyncio queue.
- Ollama setup checks installed models before `load_model()` to prevent pulls.
- Each `apps/backend/*.py` file is under 200 lines.

## Verification

- API tests: 17 passed across chat/server/services/extra modules.
- Real loopback uvicorn disconnect test passed with a fake pipeline.
- Full `python scripts/check.py`: 541 passed, 14 deselected.
- No `streamlit` text under `apps/`; `git diff --stat -- src` empty.

## Blockers / Questions

- None.
