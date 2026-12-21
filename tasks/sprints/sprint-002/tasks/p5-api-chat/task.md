# Task: Local API: chat and status

**Sprint:** `sprint-002`
**Created:** 2026-12-22

## Goal

A local server at `http://127.0.0.1:8404` answers questions as a stream, one at a time, and rejects requests from other sites. This is everything the chat page needs.

## Constraints & Context

- `docs/web_api.md` is the contract. In scope: `GET /api/health`, `GET /api/status`, `GET /api/settings`, `POST /api/chat`, "Request checks" (except uploads), "Long-running work" and "Errors".
- Out of scope: documents, collections, models, evals, serving the built page, Docker, `run.sh`, `make dev`, `python-multipart`.
- No changes in `src/`. No RAG logic in `apps/`. Get the LLM client only from `create_client()`; both `ollama` and `llama_cpp` must work (hard rule 3).
- `src/app/state.py` shows how the pipeline is put together. Do not import it: it needs Streamlit.
- `RAGPipeline.query_stream()` returns an `AnswerStream` (`src/rag/answer_stream.py`).

## Design

Package `apps/backend/`, each file under 200 lines:

| File | Holds |
| --- | --- |
| `settings.py` | `web:` section of `config/model_config.yaml`, with `WEB_PORT` on top. A host other than loopback is an `InvalidArgumentError` |
| `services.py` | Builds the pipeline once, on first use or in a background warm-up at start. Remembers success only, so it retries after Ollama comes back |
| `guard.py` | Host and Origin checks and response headers, as plain ASGI middleware. Do not use `BaseHTTPMiddleware`; it gets in the way of streaming and disconnects |
| `schemas.py` | Request models: unknown fields forbidden, ranges from the contract, `role` is `user` or `assistant` |
| `errors.py` | Maps exceptions from `src/handlers` to the contract's codes. Messages never repeat the input, a path or exception text |
| `jobs.py` | The single job lock, and the thread-to-stream bridge below |
| `routes.py`, `main.py`, `__main__.py` | Endpoints; `create_app(settings, services)`; `python -m apps.backend`, which loads `.env` |

**Streaming.** Tried on a real local server and it works:

1. The route takes the lock without waiting; if it is held, reply 409 `busy`.
2. It gets the pipeline in a worker thread. A failure here releases the lock and is a normal JSON error (503).
3. One new thread runs the whole `AnswerStream`. It passes events to an `asyncio.Queue` with `loop.call_soon_threadsafe`.
4. After the first token it sends `sources`, then that token, then the rest, then `done`. If there were no tokens, it sends `sources` just before `done`. An exception becomes one `error` event.
5. The async response generator reads the queue. Its `finally` sets a stop flag, which covers a disconnected browser.
6. The thread checks the flag before each token. In its own `finally` it closes the stream and then releases the lock.

**Offline.** Create the app with `docs_url=None, redoc_url=None, openapi_url=None` and `telemetry={"tracing": False, "metrics": False, "logs": False, "operation_spans": False, "auto_configure": False}`. FastAPI can otherwise export request data when certain environment variables are set.

**No model downloads.** `OllamaClient.load_model()` pulls a missing model. For the Ollama backend, check `list_models()` first and raise `ModelLoadError` if the model is missing.

**Sources.** `filename` comes from the chunk's `filename` metadata, otherwise the last part of `source`, for both `/` and `\\` paths. Never send the path.

## Files in scope

`apps/__init__.py`, `apps/backend/*` (new), `tests/test_api_*.py` (new), `config/model_config.yaml`, `.env.example`, `requirements.txt` (`fastapi>=0.162`, `uvicorn`), `AGENTS.md` (Commands, Env), `.github/workflows/ci.yml` (add `--cov=apps`).

## Acceptance Criteria

Every item is a test with fakes, unless it says otherwise.

- [x] A good question gives `sources`, `token`…, `done`, in that order, with the contract's fields. The tokens join to the full answer.
- [x] A low-confidence refusal gives empty `sources` and `refusal: "low_confidence"`. A failed layer 4 check gives `passed: false` with its warnings.
- [x] A `SecurityValidationError` or `ContentSanitizationError` from the pipeline gives one `error` event with code `blocked_content`. (Injection phrases in a question are stripped by the pipeline, not refused, so they need no special reply.)
- [x] An answer with no tokens still sends `sources` once, then `done`. An error before the first token sends only `error`.
- [x] A model error halfway gives one `error` event and no `done`. A server that cannot reach Ollama gives 503 `llm_unavailable`, and works again once Ollama is back.
- [x] A second question during the first gets 409 `busy`, while `/api/health` and `/api/status` still answer. The lock is free after success, model error, setup failure and disconnect.
- [x] On a real local server on a free port: a client that disconnects mid-answer causes the stream to be closed, on the same thread that ran it, and the next question works.
- [x] A foreign `Host`, a foreign `Origin`, `Origin: null`, and `Sec-Fetch-Site: cross-site` without `Origin` each get 403 on both GET and POST. The app's own origin works.
- [x] Each limit in the contract is tested just inside and just outside. Unknown fields get 422. No 422 reply contains the text that was sent.
- [x] An unexpected exception gives 500 `internal` without its message, path or traceback; the details are logged.
- [x] A missing Ollama model is never pulled: the fake's `pull` is not called.
- [x] `/docs`, `/redoc` and `/openapi.json` return 404, and `app._native_telemetry.enabled()` is false even with `FASTAPI_OTEL_AUTO_CONFIGURE=true`.
- [x] No path from `source` metadata appears in a reply, for Linux and Windows style paths.
- [x] Both backends are built through `create_client()`.
- [x] `git grep -n "streamlit" -- apps` finds nothing, and `git diff --stat -- src` is empty.
- [x] `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

The local server answers questions as a stream, one at a time, and was checked with real Ollama and the court judgment. The review fixed nine problems and rewrote the tests; see `review.md`.
