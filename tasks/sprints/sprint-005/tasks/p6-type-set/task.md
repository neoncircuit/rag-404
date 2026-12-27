# Task: Labelled set of document types

**Sprint:** `sprint-005`
**Created:** 2026-12-27

## Goal

A labelled set of documents that shows whether the local model can name a document's type, also in cases that are easy to get wrong.

## Constraints & Context

- The ten types and `unknown` are agreed, see the design in `tasks/current_sprint.md`.
- Labels are in `data/eval/document_types.jsonl`. Made-up documents are in `data/eval/document_types/` and committed. Real ones stay in `data/samples/`, which is not in git.
- Made-up documents are fictional throughout and say so in their last line, in the same words, so the line gives no hint of the type. No real patient, employee or company.
- They were written before any wording for the model exists. Rows marked `try` may be used to adjust that wording; rows marked `measure` are only measured (`docs/lessons.md`, Security Hardening).
- Made-up documents are cleaner than real ones, so results on them alone do not count as proof. The result for real documents is reported separately.
- No classifier in this task.

## Acceptance Criteria

- [x] At least 20 documents, at least two of every type and one of every type marked `measure`
- [x] At least 8 hard cases, each with the reason, including an article about a judgment, a judgment quoting a contract, a guideline citing studies, an order to an AI, and documents that fit nothing
- [x] `tests/test_document_type_set.py` checks fields, types, counts, unique names, that every made-up file loads and ends with the same line, and that no file is without a label. It needs no real document
- [x] `docs/evaluation.md` says how to add a document
- [x] At least 8 real documents (four from James, six public ones fetched by Claude): judgments, legislation, an article, guidelines, studies, drug leaflets
- [x] James has checked every label (`verified_by`)
- [x] `make check` exits 0

## Plan

1. Tests. 2. Made-up documents and labels. 3. Docs. 4. James adds real documents. 5. James checks the labels.

## Status

`done`

## Outcome

36 labelled documents, 26 made up and 10 real. No code of the app changed.
