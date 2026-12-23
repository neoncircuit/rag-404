# Review — p5-web-theme

**Verdict: PASS** (after three fixes made during the review)

## Findings, all fixed in this diff

1. **Source numbers were in the page twice** (criterion "Existing tests change only…"). `SourceList.tsx` laid a hidden, coloured copy of `[1]` over the normal text, only so the old tests kept matching. Now the number is one coloured `<span>`. The two unit tests that matched the whole line as one text now compare the text of the `summary`; the expected lines are the same.
2. **"Colours" and "Mode" stood out more than "Domain"** (design: less prominent). Labels were 16 px against 14 px. Labels and selects are now 12 px.
3. **The line at the top covered text while scrolling** (design: the line at the top of the page). It was fixed to the window. It now scrolls away with the header.

## Checked by the reviewer

- Colours are identical to the planner's file (compared with the coder's copy from before the contrast trial). No change in `src/`, `api/` or dependencies.
- Only `{"scheme","mode"}` is stored. Values are checked against the one list in `lib/look.ts`, also in the inline script. With the app's own scripts blocked, a saved Case file + Light is still drawn, so nothing flashes.
- `make check`: exit 0, Python 650 passed, frontend 139 passed (run after fixes 1 and 2). After fix 3: lint, types, 139 unit tests, build and `pnpm e2e` (6 passed) again.
- All ten looks at 760 px and 360 px with an answer, an open source, a long file name, a refusal, a warning, an error with "Ask again" and a question that is too long: no sideways scrolling, no console errors, a 3 px focus ring at all 9 keyboard stops. Pictures looked at.
- `./run.sh` and `make dev`: Night shift dark at first, Case file light after a reload, no errors or outside requests.
- The colour `grep` finds nothing.

## Remaining risk

- Checked in Chromium only.
- With `make dev`, a page opened before the API is ready logs failed requests until it starts. This is not new and does not happen with `./run.sh`.
- The ten looks were photographed before fix 3; that fix changes only the position of the decoration line.
