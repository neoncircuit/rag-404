# Task: Limit a question to chosen document types

**Sprint:** `sprint-005`
**Created:** 2026-12-28

## Goal

The user can limit a question to chosen document types, and the answer then comes from those documents only.

## Constraints & Context

- Off unless types are chosen (rule 4). `query()` and `query_stream()` match (rule 5).
- Nothing found in the chosen types: refuse and say that the search was limited (rule 6). The rest is never searched silently.
- Documents without a stored type count as `unknown`, and so do types that are no longer on the list.
- Earlier answers in a chat may come from other types. With a filter, only answers limited to the same types or fewer are sent as history.
- The Compare view gets no filter, so it answers as it was measured. Summaries are of one document and need none.
- A filter is no access control.

## Acceptance Criteria

- [x] Vector and keyword search return only passages of the chosen types, for every combination of the search switches and both answer paths (test with the real store)
- [x] Without a filter the search is asked exactly as before (test)
- [x] A refusal under a filter says so and is kept out of the history like the others (test)
- [x] The chat API takes `document_types`, and refuses an empty list and types that are not on the list (tests)
- [x] The page offers the types in the open collection if there are at least two, shows on each answer what it was limited to, and sends no history from other types (tests, browser test)
- [x] Tried in the app with the real model: a question about the ruling takes it from the judgment only
- [x] `make check`, `pnpm build`, `pnpm e2e` exit 0

## Status

`done`
