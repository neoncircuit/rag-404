# Handoff: Labelled set of document types

**State:** the made-up half is ready. The task is not finished: real documents and James' check of the labels are missing.

## What changed

- 26 made-up documents in `data/eval/document_types/`, 27 labels in `data/eval/document_types.jsonl` (one real document, the SJLS article). 16 are hard cases, 10 may be used for adjusting, 17 are only measured.
- `tests/test_document_type_set.py`, and a section in `docs/evaluation.md`.
- No app code, no dependency.

## How to check

- `make check`; the unverified labels appear as a warning, not as a failure.
- Read the documents and labels, starting with the four in `notes.md`.

## Not done

- No model has seen the set, on purpose.
- Judgments, legislation, guidelines, studies and drug information have no real example yet. A result on the made-up ones alone would look better than it is.
