# Handoff

## What changed

- `AnswerStream.model`: name of the model that was in use at the start; None for a refusal. Sent in `done` (`api/answers.py`).
- `GET /api/models` says `tested` for the names in the new setting `web.tested_models`.
- Page: `components/ModelMenu.tsx` (menu and note) and `lib/use-models.ts` replace `ModelChoice.tsx` in Settings. The menu is in Chat and Compare.
- "Written by qwen2.5:7b · 2.9 s" beside **Copy**, also in the copied text. The time moved there from the figures.
- Docs: `web_api.md`, `module5_desktop_app.md`, `demo_questions.md`, README. No new dependency.

## Decisions

- A button with a list, not a select: a select switches with every arrow key.
- Models that were not measured can be used, but the page says so as long as one is in use.
- A stopped or failed answer names no model, because the name comes with the end of the answer.

## How to verify

```bash
make check
```

## Run on the real app (own store, port 8416)

- One chat with `qwen2.5:7b`, `llama3.2:3b`, `qwen2.5:3b` and back: four right answers, each with its own name. First answers after a switch: 11 to 19 s.
- Summary of a small text file named its model. 1366 and 360 pixels looked at. No other host asked.

## Not run

- Compare on the real app with another model, llama.cpp with a real model, the other three installed models.
- The overview of a document stays from the model that was in use when it was added.
