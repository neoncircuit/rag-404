# Handoff: p5-collection-guard

## What changed

- `X-Collection` header on questions, summaries, uploads and deletions. The API compares it with the open collection while holding the job lock and answers 409 `collection_changed` (`services.check_collection()`, `CollectionChangedError`).
- The page sends the collection it shows, stops the upload queue after this reply, reads the open collection again and drops the earlier messages.
- `status` names the collection also before the models are ready.
- `api/warm_up.py`: the warm-up asks again every 5 seconds while Ollama does not answer, and ends with the server.
- `docs/web_api.md`, one lesson in `docs/lessons.md`.
- Browser test fixture: a test can name one expected HTTP status, because Chromium prints failed replies as console errors.

## Verified

- The new tests failed before the code: all four requests acted on the wrong collection.
- `check.py` exits 0 (782 passed). `pnpm lint`, `typecheck`, `test` (204 passed) and `build` exit 0. `pnpm e2e`: 16 passed.
- Real trial in Chromium with `qwen2.5:7b` and a temporary store:
  - Ollama's address began to answer after the app had started: the page was ready without a question.
  - Question in `client-b`, API restarted, second question sent with two earlier messages: 409, nothing answered. "Ask again" was sent to `default` with no earlier messages.

## Not run

- Docker image and other operating systems (CI does this after the push).
- llama.cpp in the page, Firefox, Safari, a screen reader.

## Noticed, not changed

- The Python tests write made-up events into the real `data/security_audit.log` (for example `test_refusal_history.py`), and lines into `data/outputs/rag_system.log`. This was so before this task. An audit log should hold real events only. Fixed in `p5-test-logs`.
- `python-dotenv` is imported by `api/__main__.py` and `scripts/run_eval.py` but only installed through other packages; adding it changes the allowed list in `AGENTS.md`.
