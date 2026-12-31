# Handoff

## What changed

- `docs/deck/index.html`: 5 slides and 4 backup slides, one file, no network.
- `docs/deck_notes.md`: what to say (509 words for slides 1 to 5), when to show a backup slide, source of every number.
- `apps/frontend-ts/scripts/deck-pdf.mjs`: writes the PDF. No new dependency.
- Links in `README.md` and `docs/demo_script.md`; Layout and Commands in `AGENTS.md`.
- Sprint 007 opened with the four tasks carried over from Sprint 006.

## How to verify

Open `docs/deck/index.html` in a browser. Make the PDF (inside `apps/frontend-ts/`):

```bash
node scripts/deck-pdf.mjs
```

## Checked

- Every slide measured at 1366 x 768, 1920 x 1080 and 1280 x 900 in Chromium: nothing outside the slide. Pictures at 1366 looked at. Only the file itself was loaded.
- Numbers of slides 3 and 6 recalculated from the three results files. Slide 4 equals `docs/evaluation.md`; the last run of each row equals MLflow. Slide 8 equals `docs/evaluation.md`; that count was made by hand and is not in MLflow.
- `make check` exits 0 (1387 and 333 passed).

## Not run

- Windows fonts, Firefox, Edge and a projector.
- The talk aloud with a clock.
