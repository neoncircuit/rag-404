# Handoff

## Changed

- `src/rag/chat_history.py` (new): keeps the newest messages that fit, and writes the note.
- `src/rag/pipeline.py`: one `_build_prompt` for `query()` and `query_stream()`, instead of two copies. Still 665 lines.
- `src/rag/query_rewriter.py`: same limit. If no message fits, the question stays as typed.
- `src/llm/ollama_client.py`: better token estimate.
- Tests: `test_chat_history.py` (new), `test_llm_usage.py`; fakes in three files got a context size.
- Docs: `architecture.md` (Long chats), `lessons.md`, `web_api.md`, `demo_questions.md`, `README.md`, `AGENTS.md`.

## Verify

```bash
make check
```

## Not run

- llama.cpp for real (no model file). Only fakes.
- Browser tests: the page was not changed. It already shows such notes as "Note: …".
