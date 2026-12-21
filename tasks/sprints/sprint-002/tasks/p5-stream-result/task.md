# Task: Per-call stream results

**Sprint:** `sprint-002`
**Created:** 2026-12-22

## Goal

Each `query_stream()` call returns its own sources, refusal and safety-check result, so two streams on one pipeline cannot mix them up. The web API (`p5-api`) needs this.

## Constraints & Context

- Today these live in shared attributes on `RAGPipeline` (`_last_stream_*`), read through `get_last_stream_sources()` and `get_last_stream_validation()`. A second stream overwrites the first one's values.
- They also report `validation_passed = True` before layer 4 has run, so a stream that is cut off looks as if it passed.
- No change to retrieval, prompts, answer text, MLflow params or metrics.
- `src/rag/pipeline.py` is 788 lines and must not grow (AGENTS.md rule 13). The new class goes in its own file.
- `query()` keeps its behaviour. Do not merge the duplicated code in `query()` and `query_stream()`; that is `p2-retrieve-refactor`.
- The API contract is `docs/web_api.md` ("Answering a question", "Long-running work"). Do not build any API code.

## Design

New `src/rag/answer_stream.py` with `AnswerStream`, an iterator of `str`:

| Attribute | Before it is known | After |
| --- | --- | --- |
| `sources` | `[]` | Set before the first token is returned |
| `refusal` | `None` | `"low_confidence"` when nothing passed the confidence threshold, otherwise `None` |
| `validation_passed` | `None` (not checked) | `True` or `False` once layer 4 has run; `True` for a low-confidence refusal, matching `query()` |
| `validation_warnings` | `[]` | Layer 4 warnings |
| `latency_ms` | `None` | Set when the stream finishes |

- `query_stream()` keeps its parameters and returns an `AnswerStream`. `for token in pipeline.query_stream(...)` keeps working, and nothing runs until the first token is requested.
- `close()` stops generation and ends the MLflow run. After an early `close()`, `validation_passed` stays `None`.
- `sources` and `validation_warnings` return copies, so callers cannot change the stream's state.

## Files in scope

`src/rag/answer_stream.py` (new), `src/rag/pipeline.py`, `src/app/streamlit_app.py`, `tests/test_answer_stream.py` (new), `tests/test_pipeline.py`, and `docs/interview_prep.md` or other docs only where they describe the old methods.

## Acceptance Criteria

- [x] `git grep -n "last_stream\|_clear_stream_side_channel" -- src tests` finds nothing.
- [x] A test interleaves two streams on one pipeline, with different documents or fake results, and each stream keeps its own sources and validation result.
- [x] A test closes a stream after one token: `validation_passed` is `None`, the LLM fake's generator was closed, and the MLflow run ended.
- [x] A test covers the low-confidence refusal: `refusal == "low_confidence"`, `sources == []`, `validation_passed is True`, and the same text as `query()`.
- [x] A parity test: with the same fakes, `query()` and a fully read `query_stream()` give the same answer, sources, validation result and warnings, including a failing layer 4 check.
- [x] A test shows sources are set by the time the first token arrives, and that calling `query_stream()` without iterating does no work.
- [x] Streamlit uses the returned object and shows a warning when `validation_passed` is not `True`.
- [x] `wc -l src/rag/pipeline.py` is 788 or less.
- [x] `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

`query_stream()` returns an `AnswerStream` that holds its own sources, refusal and layer 4 result. An unfinished stream now reports its check as not run. The review found that layer 4 wrongly flags short questions, which became `p5-output-check`.
