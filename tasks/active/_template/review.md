# Review

Persisted by the main agent from the code-reviewer's report. This file is the input
to the human's commit decision; it is not written by the reviewer directly.

**Date:** <YYYY-MM-DD>
**Verdict:** `PASS`

`Verdict` is exactly one of `PASS`, `CHANGES REQUESTED`, `BLOCKED`. The SessionStart
hook and the status line read this line to decide which role is needed next.

## Findings

Each finding is tied to an acceptance criterion or to a hard rule number in
`AGENTS.md`. An untethered finding is a wish, not a defect.

| # | Severity | Location | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | <Critical / Warning / Suggestion> | `file:line` | <what is wrong> | <how to fix> |

## Residual risk

Anything the reviewer could not verify, including every item listed under "Not run"
in `handoff.md`.

- <item>

## Verification run

```text
<lint / typecheck / test commands and their results>
```
