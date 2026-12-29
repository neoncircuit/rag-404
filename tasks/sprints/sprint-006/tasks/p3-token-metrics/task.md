# Task: Show how much the model reads and writes

**Sprint:** `sprint-006`
**Created:** 2026-12-29

## Goal

Under each finished answer the page shows, as labelled figures and a bar, how many tokens the model read and wrote, how fast it wrote and how full its context was. A user sees when text did not fit.

## Constraints & Context

- James asked for figures with a bar, not one line of text (2026-12-29).
- The app was not to change during this sprint. James decided to add this one.
- Both backends (rule 3), `query()` and `query_stream()` alike (rule 5), no network or real model in tests (rule 10).
- `src/rag/pipeline.py` (665 lines) must not grow (rule 13).
- Counts come from the model server or the tokenizer, never from the length of the text. No price: local tokens cost nothing.
- Ollama 0.32.5 shortens a prompt that is too long without an error and then reports only what is left (2,050 of 6,033 tokens in a trial). The page must not show that as half full.
- Not part of this task: making long chats fit.

## Acceptance Criteria

- [x] `OllamaClient` and `LlamaCppClient` report read and written tokens for `generate()` and `generate_stream()` (`tests/test_llm_usage.py`).
- [x] All model calls of one answer are added up, also the rewriting of a follow-up question and HyDE; the context figure is that of the fullest call.
- [x] A shortened prompt is reported as cut, with a full context.
- [x] `RAGResponse.usage` and `AnswerStream.usage` are equal for the same question.
- [x] The `done` event has `usage`, null if no model ran. The page shows nothing then.
- [x] The page shows the figures for chat, Compare and summaries, with a warning if text was cut.
- [x] Tried on the real model; looked at in a dark and a light look and at phone width.
- [x] `docs/web_api.md`, `docs/architecture.md`, `README.md`, `AGENTS.md` updated. `make check`, `pnpm build`, `pnpm e2e` pass.

## Status

`done`

## Outcome

The figures show under every answer. The work also showed that a long chat silently loses the safety rules and sources, because all earlier messages are sent along. The page now warns; making long chats fit is a task of its own.
