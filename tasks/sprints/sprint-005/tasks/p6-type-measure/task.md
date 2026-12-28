# Task: Measure answers with and without the filter by type

**Sprint:** `sprint-005`
**Created:** 2026-12-28

## Goal

Know whether limiting a question to document types gives better answers, and decide the default.

## Constraints & Context

- Types come from the confirmed labels, so the suggestion is not measured.
- Questions are fixed before the comparison. Some must be against the filter.

## Acceptance Criteria

- [x] Same questions with and without the filter, basic and full setup, three runs each, in MLflow
- [x] Questions whose answer is in another type are counted apart
- [x] Default decided and the reason written in `docs/evaluation.md`
- [x] `make check` exits 0

## Status

`done`
