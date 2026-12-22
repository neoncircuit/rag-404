# Task: Keep chatting after a refused question

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

After a refused question, the next question is searched and answered as usual, in the web page and in Streamlit.

## Constraints & Context

- Found in `p5-web-serve` with the real model: the query rewriter turned every later question back into the refused one.
- Both apps send refused turns in the history. The pipeline uses the history twice: to rewrite the search question, and in the answer prompt.
- Bug fix only. Rewriting of normal follow-ups does not change, and neither does the threshold.
- `query()` and `query_stream()` stay at parity (rule 5). `src/rag/pipeline.py` must not grow (rule 13).

## Design

`without_refusals(history)` in `src/rag/refusal.py` returns the history without the low-confidence refusals and the questions they answered. Both pipeline paths use it before anything reads the history, so neither app needs a change.

## Files in scope

`src/rag/refusal.py`, `src/rag/pipeline.py`, `tests/test_refusal_history.py` (new), `docs/lessons.md` if the fix teaches something new.

## Acceptance Criteria

- [x] A refused question and its refusal are dropped; other turns keep their order and content; the caller's list is not changed; empty and missing history work.
- [x] On both paths, no prompt sent to the model contains the refused question, and earlier normal turns are still there. The test fails without the fix.
- [x] If every earlier turn was refused, the question is searched as typed.
- [x] With the real model: a normal question directly after a refusal is answered, also after two refusals and with the history as Streamlit sends it. A normal follow-up is still rewritten.
- [x] `pipeline.py` has at most 777 lines. `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

Normal questions after a refusal are answered again, in the format of both apps, checked with the real model before and after the fix. A follow-up to a refused question no longer knows what it refers to. See `review.md`.
