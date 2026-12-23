# Review — p5-web-documents

**Verdict: PASS**

Code and review come from the same session, so this is a self-check, not a second pair of eyes.

## Found and fixed

1. The chat said "Another answer is still being written" for every "busy"; it can also be a document job now.
2. The rule "no document job during an answer" was tested only through the buttons. The queue has its own test now.
3. Buttons jumped to the left when the reason of a failure was long.

## Checked

- `check.py` exit 0, 707 passed; frontend lint, types, 172 tests and build; `pnpm e2e` 10 passed.
- Five deliberate breaks in the code: four made a test fail at once, the fifth led to finding 2.
- Real run in Chromium on the built page, temporary store, qwen2.5:7b: section opens by itself, preview (33,556 characters, 12 pages), add (118 chunks), answer with sources, delete, the same question gives "404: answer not found". No console error, no outside request, no file name in the API log.
- 11.5 MB PDF added through the live page.
- Screenshots of every file state in Night shift dark and Case file light at 1100 and 360 px were looked at.

## Remaining risk

See "Not run" in `handoff.md`.
