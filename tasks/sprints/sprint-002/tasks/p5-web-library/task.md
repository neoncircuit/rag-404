# Task: Summaries, collections, models and settings in the page

**Sprint:** `sprint-002`
**Created:** 2026-12-24

## Goal

The page can do everything the Streamlit app can, except its evaluation panel (`docs/web_api.md`, ground rule 7). After this, `p5-retire-streamlit` can remove Streamlit.

## Constraints & Context

- Planned, built and reviewed in one Claude Code session at the request of James.
- Uses the endpoints of `p5-api-library`; its `notes.md` lists what the page must handle. No new dependencies.

### What Streamlit has and the page lacks

| Streamlit | In the page |
| --- | --- |
| Summarize Document | "Summarise" next to each stored document |
| Active Collection, Create | Collection part at the top of "Documents", also with delete |
| Clear All | "Delete all" under the stored documents |
| Model | "Settings" section |
| Temperature, Max Tokens, Retrieved Chunks, Min Confidence | "Settings" section |
| RAM and VRAM | "Settings" section |

### Facts

1. Layer 2 passes on at most `security.retrieval.max_chunks` (5) chunks. A slider up to 20, as in Streamlit, does nothing above 5. `GET /api/settings` must send the real maximum.
2. Arrow keys on a closed select change it at once in some browsers, so switching needs a button.
3. `lib/request.ts` turns every 409 into "busy", but `exists` and `in_use` are 409 too.
4. Earlier messages are sent with each question. After a switch, text from the documents of one client would go into questions about another.
5. If the API restarts, it opens `default` again. The page must notice.

## Design

- **Summary:** an entry in the conversation, with "Reading section 3 of 12…" until its text starts. Stop works. It counts as an earlier message for follow-up questions.
- **One job at a time:** adding, deleting, collections and models share one job in the page, as they share one lock in the API.
- **After a switch of collection:** the conversation stays on the screen, but earlier messages are not sent any more.
- **Model:** the page says that the first answer after a switch takes longer.
- **Settings:** kept in memory only. Only changed values are sent.

## Acceptance Criteria

- [x] Unit tests: summary with progress, warnings, stop, failure and "Try again"; follow-up questions include it
- [x] Unit tests: collections are created, switched and deleted; existing names and failures are shown; earlier messages are not sent after a switch; a restarted API is noticed
- [x] Unit tests: models are listed and switched; failures are shown and never look like an empty list
- [x] Unit tests: only changed settings are sent; reset works
- [x] API test: the largest number of chunks in the settings is what layer 2 passes on
- [x] Unit test: nothing can be started while another job or answer runs
- [x] Browser test: summary, collection and settings with the keyboard; no outside request, console error or policy violation; fits 360 px in all five schemes
- [x] Real trial in the browser with `qwen2.5:7b`: summary, collection switch, model switch
- [x] `docs/web_api.md` and `README.md` match
- [x] `make check` and `pnpm e2e` exit 0

## Status

`done`

## Outcome

The page has every Streamlit feature except the evaluation panel. See `handoff.md` and `review.md`.
