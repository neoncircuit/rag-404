# Task: Night shift look, with five colour schemes in light and dark

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

The page has its own look, Night shift, instead of plain gray. The user can pick one of five colour schemes and light, dark or system mode, and the page remembers the choice.

## Constraints & Context

- Read `AGENTS.md`, `docs/web_api.md`, then this file.
- **No copies of the repo or of `.venv`**, and no worktrees.
- Only the look changes, plus the texts and controls named below. Do not change `src/`, `api/`, or how questions, answers, Stop and errors work. No new dependencies.
- System fonts only. Nothing may load from another host.
- Never read or print `.env`. Stop only processes you started, by process id.

### Facts measured by the planner (Next 16.5.3 build, Chromium; no need to repeat the research)

1. `schemes.css` in this folder holds all colours: five schemes, 13 variables each, as `light-dark(light, dark)`. All pairs in the table below pass. Move it to `apps/frontend-ts/app/`; do not change values.
2. The build rewrites `light-dark()` for older browsers. That works, as long as `color-scheme` is set on `:root`: `light dark` for system mode, `light` or `dark` for a fixed mode, chosen by `data-mode`.
3. Tailwind gets the colours with `@theme inline { --color-page: var(--page); … }`, then `bg-page` and so on work.
4. A small inline script in `<head>` of `app/layout.tsx` applies the saved choice before the page is drawn, so nothing flashes. The API adds the script's hash to the security policy by itself. `<html>` needs `suppressHydrationWarning`. There were no console errors.

## Design

**Schemes** (`data-scheme` on `<html>`)

| Id | Name | Headings and labels | Corners |
| --- | --- | --- | --- |
| `night` (default) | Night shift | monospace | square |
| `case` | Case file | serif | 3px |
| `clinical` | Clinical | sans-serif | 10px |
| `terminal` | Quiet terminal | monospace | 4px |
| `neon` | Full neon | monospace | square |

Answers, source texts and warnings are always in the normal sans-serif font. The default mode is `dark`.

**What each colour is for**

| Variable | Use |
| --- | --- |
| `page`, `surface` | Page; boxes, fields and the question |
| `text`, `muted` | Normal text; less important text |
| `line`, `control` | Divider lines; borders of fields and buttons |
| `accent`, `on-accent` | Send button, source numbers, badge, focus ring; text on the accent colour |
| `decor` | Decoration only: the line at the top of the page and the `//` in the name. Never for meaning |
| `warn`, `warn-bg`, `warn-text` | Refusals, safety warnings and errors in the conversation, as today |
| `error` | The "Too long" text |

**Contrast** (at least): `text` on `page` and `surface` 7; `warn-text` on `warn-bg` 7; `muted`, `accent` and `error` on `page` and `surface` 4.5; `on-accent` on `accent` 4.5; `control` on `page` and `surface` 3.

**Page**
- Name: `RAG//404`, read by screen readers as "RAG-404".
- Badge next to it: "Offline: your documents stay on this computer".
- Refusal title: "404: answer not found", followed by "Not enough evidence in your documents."
- Sources in a bordered box, with the number in the accent colour. The text of each source line stays the same.
- Two labelled selects, "Colours" and "Mode" (System, Light, Dark), in the header but less prominent than Domain.
- No glow, flicker, glitch or moving effects.
- No fixed Tailwind colours (`gray-…`, `amber-…`, `red-…`, `white`) may remain in `app/` and `components/`.

**Saving**
- `localStorage`, key `rag-404-look`, value `{"scheme": …, "mode": …}`. Nothing else is stored.
- Unknown or damaged values, and blocked storage, give the default without an error. Check values against the list of names before use, in the script too.
- Keep the scheme names in one place in `lib/`; the script, the selects and the tests use that list.
- Change rule 5 in `docs/web_api.md`: conversations stay in memory; only the look is stored.

## Acceptance Criteria

Write tests first where a test is possible.

- [x] A unit test reads the CSS file and checks every contrast pair above for all schemes in both modes. It fails when one colour is made too weak (try it, then undo)
- [x] A unit test checks that each scheme in the list has all 13 variables, and that the CSS has no other schemes
- [x] Unit tests: a choice is saved and applied; damaged, unknown or blocked storage gives the default; no question or answer is ever stored
- [x] Browser test: after choosing Case file and Light and reloading, the page has those colours. The existing check for outside requests, console errors and policy violations passes
- [x] Browser test: in System mode, the page follows the system's light and dark setting
- [x] Existing tests change only where a text named above changed
- [x] `grep -rnE "(gray|amber|red)-[0-9]|(bg|text)-white" apps/frontend-ts/app apps/frontend-ts/components` finds nothing
- [x] The page works by keyboard with a visible focus ring, and at 360 px wide nothing overlaps or scrolls sideways, in all five schemes
- [x] Screenshots of all ten combinations with an answer, sources, a refusal and a warning were looked at. Save them outside the repo and name the folder in `notes.md`
- [x] `make check` and `pnpm e2e` exit 0. `./run.sh` and `make dev` show the new look, also after a reload

## Plan

1. Scheme list, `schemes.css` and the contrast tests.
2. Saving, the script in the layout and the two selects.
3. Replace the fixed colours, component by component; then the name, badge, refusal and sources.
4. Browser tests, screenshots, `docs/web_api.md` and one line about the schemes in `README.md`.

If something does not work as described here, stop and write it in `handoff.md` instead of changing the design.

## Status

`done`

## Outcome

The page has the Night shift look and five colour schemes, each in light, dark and system mode. The choice is kept in `localStorage` and applied before the page is drawn. The review simplified the source numbers, made the two selects quieter and let the top line scroll away. Two unit tests now read the source line in another way; the expected text is the same.
