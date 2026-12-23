# Review — p5-web-results

**Verdict: PASS**

Plan, code and review come from the same session, so this is a self-check, not a second pair of eyes.

## Found and fixed

1. When the list loaded and the chosen run did not, the error message could disappear and leave an empty view.
2. The injection measure was explained as a refusal. It only looks for the planted words, so an answer that declines and repeats them also fails. The page says so now.
3. "only the first 1 question".

## Checked

- `check.py` exit 0, 722 passed; frontend lint, types, 183 tests and build; `pnpm e2e` 12 passed.
- All four real runs in Chromium: each of the 102 values on the page equals the value recalculated from the single questions in the files, with the right counts. The files are unchanged (SHA-256).
- Night shift dark at 1000 px and Case file light at 360 px were looked at.

## Remaining risk

See "Not run" in `handoff.md`.
