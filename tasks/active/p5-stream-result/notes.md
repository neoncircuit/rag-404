# Scratchpad & Notes

## Observations

- Test-first failed initially because `src/rag/answer_stream.py` did not exist.
- Added `AnswerStream` as a lazy iterator; no work occurs at `query_stream()` call time.
- Removed `_last_stream_sources`, `_last_stream_validation_passed`, `_last_stream_validation_warnings`, `get_last_stream_sources()`, `get_last_stream_validation()`, and `_clear_stream_side_channel()`.
- Streamlit now captures the returned object and warns for `validation_passed is not True`.
- `pipeline.py` is 786 lines.

## Verification

- Focused stream suite: 44 passed.
- Shared side-channel grep: no output.
- `python scripts/check.py`: 506 passed, 14 deselected, format/lint/unit all pass.

## Blockers / Questions

- None.
