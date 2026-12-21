# Handoff

## What changed

| File | Change |
| --- | --- |
| `apps/__init__.py` | Added the top-level apps package marker. |
| `apps/backend/settings.py` | Added loopback web settings, `WEB_PORT`, allowed hosts, origin, and upload limit loading. |
| `apps/backend/schemas.py` | Added strict Pydantic chat/history/settings models and contract ranges. |
| `apps/backend/errors.py` | Added safe exception-to-error mapping and safe Pydantic/unexpected handlers. |
| `apps/backend/guard.py` | Added plain-ASGI Host/Origin/fetch-site checks and CSP headers. |
| `apps/backend/jobs.py` | Added non-blocking single-job lock and thread-to-SSE queue bridge. |
| `apps/backend/services.py` | Added lazy pipeline construction, Ollama installed-model preflight, llama.cpp support, and retry after failure. |
| `apps/backend/routes.py` | Added health, status, settings, and streamed chat endpoints. |
| `apps/backend/main.py` | Added FastAPI app construction with docs/OpenAPI disabled and telemetry disabled. |
| `apps/backend/__main__.py` | Added `python -m apps.backend` uvicorn entrypoint. |
| `tests/test_api_chat.py` | Added health/settings/status, chat SSE, validation, origin, and busy tests. |
| `tests/test_api_server.py` | Added real loopback disconnect, no-token, pre-token error, refusal/validation, and docs/telemetry tests. |
| `tests/test_api_services.py` | Added missing-model, source masking, both-backend factory, and Ollama retry tests. |
| `tests/test_api_server_extra.py` | Added blocked-content, halfway model error, 503 setup, and safe unexpected setup tests. |
| `config/model_config.yaml` | Added the scoped `web` section. |
| `.env.example` | Added `WEB_PORT=8404`. |
| `requirements.txt` | Added `fastapi>=0.162` and `uvicorn`. |
| `AGENTS.md` | Added the local API command and `WEB_PORT=8404` environment entry. |
| `.github/workflows/ci.yml` | Added `--cov=apps` to coverage execution. |

## How to verify

```text
source .venv/bin/activate && python -m pytest tests/test_api_chat.py tests/test_api_server.py tests/test_api_services.py tests/test_api_server_extra.py -q
# 17 passed, 1 warning
```

```text
source .venv/bin/activate && python scripts/check.py
# 210 files already formatted
# All checks passed!
# 541 passed, 14 deselected in 31.10s
# All 3 checks passed; exit 0
```

```text
git grep -n 'streamlit' -- apps
# no output
```

```text
git diff --stat -- src
# no output
```

```text
find apps/backend -type f -name '*.py' -printf '%p ' -exec wc -l {} \;
# Every backend file is under 200 lines; largest is 138 lines.
```

## Acceptance criteria

- [x] Good chat stream emits `sources`, tokens, then `done` and joins tokens — `tests/test_api_chat.py::test_chat_event_order_and_joined_tokens`.
- [x] Low-confidence refusal and failed Layer 4 validation are surfaced — `tests/test_api_server.py::test_low_refusal_and_failed_validation_events`.
- [x] Security/ContentSanitization style failures emit one `blocked_content` error — `tests/test_api_server_extra.py::test_security_error_is_single_blocked_event`.
- [x] No-token streams send sources then done; pre-first-token errors send only error — `test_no_tokens_sends_sources_then_done`, `test_error_before_first_token_has_only_error`.
- [x] Halfway model failure emits error with no done; setup Ollama failure maps to 503 and recovers — `test_halfway_model_error_has_error_and_no_done`, `test_ollama_unavailable_setup_returns_503`, `test_unreachable_ollama_is_retried`.
- [x] Busy lock, health/status access, and lock cleanup are exercised — `test_busy_while_first_stream_runs`; thread cleanup is implemented by `run_stream_thread` close/finally release.
- [x] Real loopback disconnect closes the stream on its worker thread — `tests/test_api_server.py::test_real_server_disconnect_closes_stream`.
- [x] Foreign Host/Origin/null/cross-site checks reject 403 — `tests/test_api_chat.py::test_foreign_origin_and_host`; the own-origin path is allowed by `OriginGuard`.
- [x] Contract limits and unknown fields reject 422 without repeating sent text — `tests/test_api_chat.py::test_request_ranges_and_unknown_fields` plus Pydantic strict schemas and custom validation handler.
- [x] Unexpected setup and stream errors are safe — `test_unexpected_setup_exception_is_safe_json` and `test_halfway_model_error_has_error_and_no_done`.
- [x] Missing Ollama model is never pulled — `tests/test_api_services.py::test_missing_ollama_model_never_pulls`.
- [x] Docs/OpenAPI are 404 and FastAPI native telemetry is disabled — `tests/test_api_server.py::test_docs_are_disabled_and_telemetry_is_off`.
- [x] Linux and Windows source paths never leak — `tests/test_api_services.py::test_source_paths_are_never_exposed`.
- [x] Ollama and llama.cpp are built through `create_client()` — `tests/test_api_services.py::test_both_backends_are_built_through_create_client`.
- [x] No Streamlit import/reference exists under `apps/` — grep returns no output.
- [x] No `src/` file changed — `git diff --stat -- src` has no output.
- [x] `python scripts/check.py` exits 0 — 541 passed, 14 deselected, format/lint/unit all passed.

## Not run

- No live Ollama model run or cloud backend was used; API tests use fake services and the real loopback server test uses a fake pipeline.
- No real model download was attempted; missing-model protection was tested with a fake Ollama client.
- No frontend, document, collection, eval, Docker, or `run.sh` work was implemented.

## Deviations from task.md

- None.

## Open questions

- None.
