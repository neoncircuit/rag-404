# Task: Keep facts of different documents apart in an answer

**Sprint:** `sprint-005`
**Created:** 2026-12-28

## Goal

An answer about one case or patient does not contain facts of another one.

## Constraints & Context

- Built off by default (rule 4), turned on by James after the measurement. The same in both answer paths (rule 5), no file names in the prompt (`p2-source-name`).
- Text shown to the model passes layer 2.
- The wording is adjusted on `try` questions only.

## Acceptance Criteria

- [x] With the setting on, passages of more than one document say which document they are from; with one document or the setting off the prompt is unchanged (tests, both paths)
- [x] Measured with the real model, with and without, three runs, in MLflow, in the basic and the full setup
- [x] Fewer mixed-up answers, and no fewer right ones
- [ ] No mixed-up answer left: met in the basic setup, 3 of 99 left in the full setup, all on one question
- [x] `make check` exits 0

## Status

`done`
