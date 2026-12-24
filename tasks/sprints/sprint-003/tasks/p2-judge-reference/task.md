# Task: Judge answers against the expected notes

**Sprint:** `sprint-003`
**Created:** 2026-12-24

## Goal

The judge sees the notes James checked for each question, so an answer that is wrong, or that says "the documents do not say" when they do, no longer scores 4 or 5 everywhere.

## Constraints & Context

- Background: `docs/lessons.md`, "The judge is too generous".
- Faithfulness and relevance keep their prompts, so those two scores stay comparable with the legal baseline. Completeness does not.
- No change to retrieval, generation or the app. Judge code, results files and the Results view only.
- `schema_version` stays 1: only fields are added, and the page must still show older files.
- The web API never sends answers or retrieved text (`docs/web_api.md`).
- `src/rag/evaluator.py` is already over 200 lines and must not grow.
- Tests use fakes. No cloud judge call in this task; the new legal baseline is a separate step that James starts.

## Acceptance Criteria

- [x] Completeness is scored against `expected_answer_notes` when there are notes, and as before without them (`tests/test_judge_reference.py`)
- [x] A new correctness score (1-5) compares the answer with the notes; it is averaged, logged to MLflow and shown in the Results view
- [x] The faithfulness and relevance prompts are unchanged and never contain the notes
- [x] A golden row without notes stops the run with its line number
- [x] Gemini 503 and Anthropic 503/529 are retried like 429; other errors still are not
- [x] Each entry in `retrieved` of the results JSON has its text; the API does not send it
- [x] The Results view warns about a run judged without the notes
- [x] A local trial scores stored baseline answers that were read by hand, right and wrong ones, and the result is in `handoff.md`
- [x] `make check` and `pnpm e2e` exit 0; docs updated

## Plan

1. Tests first, seen failing.
2. Prompts, evaluator, runner, retry, results file.
3. Results view.
4. Local trial with Ollama, docs, review.

## Status

`done`

## Outcome

The judge now compares answers with the checked notes, retries a busy service, and the results file keeps the retrieved text. On stored baseline answers the new score caught every known wrong one that could be identified. The legal baseline was run again with it the same day, with Gemini, after James agreed (`docs/lessons.md`).
