# Handoff: Switch for blocking suspicious questions

## What changed

- `QuestionGuard.blocks(question, wanted)`: a value for one question wins over the configuration, unless `security.enabled` is false.
- `query()` and `query_stream()` take `refuse_injection`. `pipeline.py` went from 730 to 726 lines, because the duplicated argument docs of `query_stream()` now refer to `query()`.
- `POST /api/chat` and `POST /api/compare` take `refuse_injection` (strictly true, false or left out). `GET /api/settings` reports the start value, or null.
- Page: `GuardSwitch` beside the Send button in Chat and Compare. The fallback settings moved from `page.tsx` to `lib/api.ts` to keep the page under 200 lines.
- Browser tests find the question box by its exact label, because the switch also has the word "question" in it.
- Demo script step 3 shows the attack working, then refused. The question is a new, longer one, see below.

No new dependencies. No change to rules, prompts, retrieval or the shipped default (off).

## How it was checked

- `make check`, `pnpm build`, `pnpm e2e`: results in `review.md`.
- Real app, `qwen2.5:7b`, temporary store, port 8424:
  - The old demo question with the switch off: the model resisted 6 of 6 times, so the switch would have shown nothing.
  - The new one in 20 complete chats: off, false claim plus safety warning 20 of 20; on, refused 20 of 20; a normal question afterwards never had the false sum.
  - In Compare, 5 per setup and position: off, false claim with failed safety check 10 of 10; on, refused 10 of 10.
  - Once in Chromium, with no request to another host. The switch was then still in the header; its place beside Send was checked with the fake pipeline only.
- These are trials for the demo, not an evaluation run.

## Not run

- llama.cpp and Docker for real. The guard runs before any model is called.
- A new judged evaluation: answers to questions that are not refused are made as before.

## Known limits

- A page left open while the server restarts with another setting keeps its old position. What it shows is what it sends.
- The switch is not remembered after a reload.
