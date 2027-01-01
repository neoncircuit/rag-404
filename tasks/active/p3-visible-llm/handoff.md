# Handoff

## What changed

- `src/rag/answer_stream.py`: `announce()` records the sources and hands over an empty text. `query_stream()` uses it, so the text joined together is the same as before. `pipeline.py` has the same number of lines.
- `api/answers.py`: `sources` carries `model`. Empty texts were already left out of the events.
- Page: new `components/Byline.tsx` (what happens now, then who wrote it) above the answer; the small grey line beside the buttons is gone. Wording of the model button, its list, refusals and copied text.
- Docs: `web_api.md`, `README.md`, `module5_desktop_app.md`, and in `demo_script.md` what to point at and say during the first answer.

## Checked

- `make check`: exit 0, 1389 Python and 334 page tests. `pnpm build`: exit 0. `pnpm e2e`: 27 passed, also at 360 pixels.
- Real app with `qwen2.5:7b` on a temporary store, one try each: the page named the model 0.6 s after the question, the first word came at 1.8 s. A follow-up question: 0.9 s and 2.0 s. A blocked order named no model.

## Not run

- A refusal for weak evidence in the real app (covered by tests), llama.cpp, and a summary in the real app.
- The README clip still shows the old wording.
