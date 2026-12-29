# Handoff

## Changed

- `src/llm/usage.py` (new), `base.py`, `ollama_client.py`, `llama_cpp_client.py`: count the calls of one answer.
- `src/rag/answer_stream.py`, `src/rag/pipeline.py` (still 665 lines): `usage` for both answer paths and summaries.
- `api/answers.py`: `usage` in the `done` event.
- Page: `components/AnswerMetrics.tsx` (new), `Answer.tsx`, `lib/api-types.ts`, `chat-events.ts`, `chat-state.ts`.
- Tests: `tests/test_llm_usage.py`, `tests/test_answer_usage.py`, `tests/answer-metrics.test.tsx`, one browser test extended. Fakes and saved replies have the new field.
- Docs: web_api, architecture, module 5, demo_questions, README, AGENTS.

No new dependency. No setting, because no answer changes.

## Verify

`make check`; in `apps/frontend-ts`: `pnpm build`, then `PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e`.

## Not run

- llama.cpp with a real model: there is no GGUF file on this computer. Only fakes.
- A summary with figures on the real model. The summary path has a test with a fake model.
- Docker, a real phone.

## Follow-up

Long chats: send only as much history as fits.
