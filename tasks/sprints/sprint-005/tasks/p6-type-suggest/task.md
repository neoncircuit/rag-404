# Task: Suggest and correct document types

**Sprint:** `sprint-005`
**Created:** 2026-12-27

## Goal

Every stored document has a type that the user can see and correct. If switched on, the local model suggests it when a file is added.

## Constraints & Context

- Design and limits: `tasks/current_sprint.md` (Design). Set: `data/eval/document_types.jsonl`; the wording is adjusted only on rows marked `try`.
- The suggestion is off by default (rule 4). The menu is always there: it changes no answer.
- `src/rag/pipeline.py` must not grow. `api/` holds no RAG logic. No new dependency.
- A type is stored with every passage as `document_type`, and `document_type_by` says `model` or `user`.
- Not included: filtering by type (`p6-type-filter`).

## Acceptance Criteria

- [x] `src/rag/document_types.py` reads the first 2000 characters after layer 1, accepts only a word from the configured list, and turns anything else and every failure into `unknown`. Tests cover both, and an upload whose suggestion fails is still stored
- [x] With the suggestion off the model is not called during an upload (test)
- [x] A type set by the user survives adding the same file again, also with the suggestion on (test with the real store)
- [x] `GET /api/documents` gives the type; `PUT /api/documents/{id}/type` sets it, refuses a type that is not on the list, and takes the job lock (tests)
- [x] The document list has a type menu for each document that says who chose the type (page test and browser test)
- [x] A run on the 26 `measure` rows is logged to MLflow with a table of what was mistaken for what; at least 9 of 10 are right. If not, the suggestion is taken out and only the menu stays
- [x] The page and `docs/privacy.md` say that a type is a label and protects nothing
- [x] `make check`, `pnpm build` and `pnpm e2e` exit 0; tried in the real app with the real model

## Plan

1. Suggestion and measurement. Stop and drop the suggestion if it misses the mark.
2. Storage and API.
3. Page.
4. Docs, checks, review.

## Status

`done`
