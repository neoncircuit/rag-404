# Task: Tell articles from judgments

**Sprint:** `sprint-005`
**Created:** 2026-12-28

## Goal

The suggested type tells an article about a judgment from the judgment itself.

## Constraints & Context

- Before: both articles in the set were called judgments (`p6-type-suggest`).
- New made-up documents were written before the wording was touched: four to adjust (`try`), four to measure (`measure`).
- Only `try` rows are used while adjusting. The set is measured once, with the final wording.
- The two known articles count as before, but the new ones show whether the change works in general.

## Acceptance Criteria

- [x] At least 3 new `try` and 3 new `measure` articles, and one new judgment for each use; the tests of the set pass
- [x] James has checked the new labels (`verified_by`)
- [x] At least 2 of the 3 new articles for measuring are named right in every run
- [x] At least 9 of 10 of all `measure` rows are right in every run, and no row that was right before is wrong now
- [x] The run is logged to MLflow and `docs/evaluation.md` shows the new result
- [x] `make check` exits 0

## Status

`done`
