# Task: Summaries that keep cited cases apart and get names and years right

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

A summary names the document's own case or subject, year, court and outcome correctly, and does not give it facts of a case that is only cited.

## Constraints & Context

- Found on 2026-12-30: of 4 summaries of the article, two dated the case 1994, one 1985, and one mixed *Ochoa's case* into it.
- Likely cause: each section is summarised without knowing which document it belongs to. The start of the document, which names the case, is one of many equal parts at the end.
- Idea: every section prompt says how the document begins and asks to name cases that are only cited; the final prompt gets the start and the end of the document itself.
- New generation feature: off by default, tests for both states (rule 4). Turned on only if the measurement supports it, and James decides.
- All four security layers stay (rule 5). Every prompt must fit the context.
- The document used for trying out the wording (`try`) is not part of the result (`measure`).
- Facts were written from the documents before any change was made. Patterns cannot see mixed-up cases, so all summaries are read as well.

## Acceptance Criteria

- [x] `data/eval/summary_facts.jsonl` and `scripts/eval_summaries.py`, logged in MLflow, with tests for the scoring.
- [ ] Measured before and after on the same documents, 3 runs each.
- [x] The feature can be switched, is tested on and off, and off gives the same prompts as before.
- [x] No prompt is larger than the context, also with the additions (test).
- [ ] Time per summary before and after is reported.
- [ ] Docs updated. `make check` passes.

## Status

`in-progress`

## Outcome

