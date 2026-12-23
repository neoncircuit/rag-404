# Handoff — p5-web-theme

## What changed

| File | Change |
| --- | --- |
| `apps/frontend-ts/app/schemes.css` | Moved from `tasks/active/p5-web-theme/schemes.css` unchanged; exact values kept. |
| `apps/frontend-ts/app/globals.css` | `@theme inline` colour variables, per-scheme fonts/radii, `color-scheme` for system/light/dark, visible accent `:focus-visible` ring. |
| `apps/frontend-ts/app/layout.tsx` | Default `data-scheme="night"` / `data-mode="dark"`, `suppressHydrationWarning`, inline head script from `LOOK_INIT_SCRIPT`. |
| `apps/frontend-ts/app/page.tsx` | Header name `RAG//404` with screen-reader label `RAG-404`, offline badge, top decor line, look controls, theme classes. |
| `apps/frontend-ts/lib/look.ts` | Single list of 5 schemes and 3 modes, labels, storage key/format, validation, read/save/apply, inline script generator. |
| `apps/frontend-ts/lib/use-look.ts` | Hydration-safe look store/hook applying and saving choices. |
| `apps/frontend-ts/components/LookControls.tsx` | Labelled `Colours` and `Mode` selects, quieter than `Domain`. |
| `apps/frontend-ts/components/Answer.tsx` | Refusal text `404: answer not found` + sentence; warn variables; theme classes; unchanged answer/Stop/error behaviour. |
| `apps/frontend-ts/components/SourceList.tsx` | Bordered source box, accent source number, unchanged source line text. |
| `apps/frontend-ts/components/QuestionBox.tsx` | Theme classes; `Too long` uses `error`; Send/Stop theme colours. |
| `apps/frontend-ts/components/DomainSelect.tsx` | Theme classes only. |
| `apps/frontend-ts/components/Disclaimer.tsx` | Theme text colour only. |
| `apps/frontend-ts/components/StatusLine.tsx` | Theme text colour only. |
| `apps/frontend-ts/tests/chat-page.test.tsx` | Only refusal text expectation updated to the named new wording. |
| `apps/frontend-ts/tests/theme-css.test.ts` | New: CSS scheme/variable shape and all contrast pairs in both modes. |
| `apps/frontend-ts/tests/look.test.ts` | New: saving, applying, damaged/unknown/blocked storage, script validation. |
| `apps/frontend-ts/tests/theme-page.test.tsx` | New: page apply/remember, fallback default, no question/answer stored. |
| `apps/frontend-ts/e2e/theme.spec.ts` | New: Case file + Light reload colours and System mode light/dark following. |
| `docs/web_api.md` | Rule 5 now says conversations stay in memory and only the look is stored. |
| `README.md` | One line about the five schemes and remembered light/dark/system choice. |

No changes to `src/`, `api/`, question/answer/Stop/error behaviour, or dependencies. No commit was made.

## How to verify

Commands run on the final code:

```text
make check
# PASS, exit 0: ruff + pytest checks passed; Python 650 passed, 14 deselected; frontend lint/typecheck 139 tests passed and build passed
```

```text
cd apps/frontend-ts
PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e
# PASS, exit 0: 6 passed (4 existing + 2 new theme browser tests)
```

```text
./run.sh
# Built and served on 127.0.0.1:8404; default night/dark; Case file + Light survived reload with case colours (#faf7f0 background, #23211c text)
```

```text
make dev
# API on 8404 and live page on 8405; the same Case file + Light reload check passed on 8405
```

```text
grep -rnE "(gray|amber|red)-[0-9]|(bg|text)-white" apps/frontend-ts/app apps/frontend-ts/components
# no matches
```

Additional checks (scripts outside the repo, logs in `/tmp/opencode/`):

- Contrast test sensitivity: changed `night` light `--text` to `#999999`, `tests/theme-css.test.ts` failed (`2.85 < 7`), then restored the original `schemes.css` (`diff` identical).
- Ten screenshots in `/tmp/opencode/p5-web-theme-screenshots/` (`<scheme>-<light|dark>.png`), each with an answer, two sources, a refusal and a safety warning; all inspected, no console errors, no outside requests, no horizontal overflow.
- 360 px check across all five schemes in light and dark (with all conversation states): `scrollWidth = innerWidth = 360`, body width 360, no overlapping controls, no elements outside the viewport.
- Keyboard check across all five schemes in both modes: tab order reaches New chat, Domain, Colours, Mode, Question, Send and Sources summary; every focused control shows the 3 px solid accent outline; Space opens a source; keyboard changes Colours/Mode and saves the look.

## Acceptance criteria

- [x] A unit test reads the CSS file and checks every contrast pair above for all schemes in both modes. It fails when one colour is made too weak (try it, then undo) — `tests/theme-css.test.ts`; verified by temporarily weakening `--text` on `night` light (`2.85 < 7` failure) and restoring the file.
- [x] A unit test checks that each scheme in the list has all 13 variables, and that the CSS has no other schemes — `tests/theme-css.test.ts` parses `app/schemes.css` and compares selector/variable sets to `SCHEMES` and the 13 names.
- [x] Unit tests: a choice is saved and applied; damaged, unknown or blocked storage gives the default; no question or answer is ever stored — `tests/look.test.ts` and `tests/theme-page.test.tsx`.
- [x] Browser test: after choosing Case file and Light and reloading, the page has those colours. The existing check for outside requests, console errors and policy violations passes — `e2e/theme.spec.ts` using the existing guarded `fixture.ts`.
- [x] Browser test: in System mode, the page follows the system's light and dark setting — `e2e/theme.spec.ts` emulates both colour schemes and checks computed backgrounds.
- [x] Existing tests change only where a text named above changed — only `tests/chat-page.test.tsx` refusal assertion changed; all other existing tests untouched.
- [x] `grep -rnE "(gray|amber|red)-[0-9]|(bg|text)-white" apps/frontend-ts/app apps/frontend-ts/components` finds nothing — verified with the exact command (no matches).
- [x] The page works by keyboard with a visible focus ring, and at 360 px wide nothing overlaps or scrolls sideways, in all five schemes — verified by Playwright measurements across all five schemes in light and dark; results recorded in `notes.md`.
- [x] Screenshots of all ten combinations with an answer, sources, a refusal and a warning were looked at. Save them outside the repo and name the folder in `notes.md` — `/tmp/opencode/p5-web-theme-screenshots/`, all ten inspected; folder named in `notes.md`.
- [x] `make check` and `pnpm e2e` exit 0. `./run.sh` and `make dev` show the new look, also after a reload — verified; results recorded in `notes.md`.

## Not run

- Python integration suite (`pytest -m integration`), Streamlit and Docker Compose were not run; they are outside this task's acceptance criteria and no Python/API code changed.
- Full visual review was at 1000 px and 360 px in Chromium (Playwright); other browsers were not separately checked.

## Deviations from task.md

- None. `schemes.css` was moved out of the task folder as instructed; no schema values changed.

## Open questions

- None.
