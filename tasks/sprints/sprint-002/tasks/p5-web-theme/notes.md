# Notes — p5-web-theme

## What was done

- Moved `schemes.css` from the task folder to `apps/frontend-ts/app/schemes.css` without changing values (verified identical to the original with `diff`).
- Added `lib/look.ts` as the single source of scheme/mode names, defaults, storage key (`rag-404-look`), validation, save/read, DOM apply, and the inline head-script generator. The script embeds the lists from `lib/look.ts` and validates stored values before use.
- Added `lib/use-look.ts` using `useSyncExternalStore` with a default server snapshot; this keeps hydration clean and applies/saves choices without a flash (the head script runs before paint).
- Added `components/LookControls.tsx` with labelled `Colours` and `Mode` selects; kept them smaller and muted compared with `Domain`.
- Updated `app/globals.css` with `@theme inline` colour tokens, per-scheme heading/label fonts and corner radii, `color-scheme` for system/light/dark modes, and a visible accent focus ring. Answers, source lines and warning text stay in the system sans-serif stack.
- Updated the layout with `<html data-scheme="night" data-mode="dark" suppressHydrationWarning>` and the inline head script.
- Updated `app/page.tsx` with `RAG//404` (`aria-label="RAG-404"`), the offline badge, top decor line, and theme classes.
- Replaced fixed Tailwind colours in `app/` and `components/` with scheme variables, changed the refusal title/text, boxed the sources with accent numbers, and moved warning/error boxes to the warn variables. No `src/` or `api/` code changed.
- Updated `docs/web_api.md` rule 5 and added one README line about the schemes and remembered choice.
- Tests added: `tests/theme-css.test.ts` (CSS parser + WCAG contrast checks for all schemes/modes), `tests/look.test.ts` (storage validation, blocked storage, script), `tests/theme-page.test.tsx` (apply/save/reload, invalid storage, no question/answer stored), and `e2e/theme.spec.ts` (Case file + Light reload, System mode dark/light). Existing refusal assertion updated for the new text.

## Measurements

- Contrast test sensitivity check: temporarily changed `night` light `--text` to `#999999`; `tests/theme-css.test.ts` failed with `night/light: text (#999999) on surface (#ffffff) = 2.85` (expected >= 7). Restored the exact CSS file (`diff` identical to original).
- `make check`: exit 0; Python `650 passed, 14 deselected` (ruff + pytest checks passed), frontend `139 passed`, lint/typecheck/build all passed.
- `PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e`: exit 0, `6 passed` (4 existing + 2 new theme tests; external-request/console/CSP guard active).
- Screenshots of all ten scheme/mode combinations with an answer, two sources, a refusal and a safety warning were generated and inspected:
  - Folder: `/tmp/opencode/p5-web-theme-screenshots/` (outside the repo)
  - Files: `night-light.png`, `night-dark.png`, `case-light.png`, `case-dark.png`, `clinical-light.png`, `clinical-dark.png`, `terminal-light.png`, `terminal-dark.png`, `neon-light.png`, `neon-dark.png`
  - All ten loaded with `errors: []`, `outside: []`, no horizontal overflow (`scrollWidth = clientWidth`), and the expected computed background/text colours. Visually checked each image: colours, fonts, corners, badge, top decor line, source numbers and warnings render as designed.
- 360 px width check at all five schemes in both light and dark (with answer, sources, refusal and warning): `scrollWidth = 360 = innerWidth`, body `scrollWidth = 360`, no overlapping interactive elements, no elements extending outside the viewport.
- Keyboard check at all five schemes in both light and dark: tab order reached `New chat`, `Domain`, `Colours`, `Mode`, `Question`, `Send`, and a source `Summary`; every focused control had a 3 px solid accent outline matching the badge accent colour; Space opened the source details; keyboard changed `Colours` (night → case) and `Mode` (dark → light) and saved `{"scheme":"case","mode":"light"}`.
- `./run.sh`: built and served on 8404; initial look night/dark (`rgb(18, 19, 28)`), after choosing Case file + Light and reloading: `case`/`light`, background `rgb(250, 247, 240)`, text `rgb(35, 33, 28)`, stored `{"scheme":"case","mode":"light"}`, no console errors/outside requests.
- `make dev`: API on 8404 and live page on 8405; the same browser check on 8405 passed after reload. Processes started for checks were stopped by PID; no leftover listeners on 8404/8405/8415/8416.
- Grep check `(gray|amber|red)-[0-9]|(bg|text)-white` in `apps/frontend-ts/app apps/frontend-ts/components`: no matches.

## Blockers / Questions

- None.

## References

- Task: `tasks/active/p5-web-theme/task.md`
- Screenshots: `/tmp/opencode/p5-web-theme-screenshots/`
- Check logs: `/tmp/opencode/theme-make-check.log`, `/tmp/opencode/theme-shots-summary.json`, `/tmp/opencode/theme-360-summary.json`, `/tmp/opencode/theme-keyboard-summary.json`
