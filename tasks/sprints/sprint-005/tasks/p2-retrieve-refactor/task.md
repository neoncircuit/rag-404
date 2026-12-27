# Task: One shared search step for both answer paths

**Sprint:** `sprint-005`
**Created:** 2026-12-28

## Goal

`query()` and `query_stream()` find passages through the same code, so the filter by type has to be built only once.

## Constraints & Context

- No change in behaviour. The two copies were identical before.
- Layer 2 stays visible in both paths and is not part of the search step.
- `src/rag/pipeline.py` must not grow (rule 13).

## Acceptance Criteria

- [x] The search from HyDE to re-ranking exists once, in `src/rag/passage_search.py`; a test fails if one path gets its own copy again
- [x] Recorded results and prompts are identical before and after, for all 8 combinations of the switches and both paths
- [x] `src/rag/pipeline.py` is shorter than before (726 lines)
- [x] `make check` exits 0

## Status

`done`
