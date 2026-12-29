# Task: Keep long chats inside the context of the model

**Sprint:** `sprint-006`
**Created:** 2026-12-29

## Goal

A long chat no longer pushes the safety rules and sources out of the prompt. The newest questions and answers that fit are sent, and the user is told when older ones were left out.

## Constraints & Context

- Found by `p3-token-metrics`: the eleventh question of a real chat was cut by Ollama without an error. James asked for the fix (2026-12-29).
- Rules, sources, question and room for the reply come first; history gets what is left.
- Applies to the answer and to the rewriting of a follow-up question, in `query()` and `query_stream()` alike (rule 5), for both backends (rule 3).
- `src/rag/pipeline.py` (665 lines) must not grow (rule 13).
- No switch: this repairs a fault and does not change short chats.
- Not part of this task: a larger context, or a summary of older messages.

## Acceptance Criteria

- [x] A prompt with 20 long messages fits, with rules, all sources and the question in it (test for both answer paths and for the rewriter).
- [x] The newest pairs are kept, whole and in order. A short chat gives exactly the same prompt as before.
- [x] The answer carries a note when messages were left out, and still passes the safety check.
- [x] On the real model, the chat of eleven detailed questions and more never shows "The text did not fit".
- [x] `docs/architecture.md` and `docs/lessons.md` updated. `make check` passes.

## Status

`done`

## Outcome

Built. Four chats on the real model with 61 questions, none cut.
