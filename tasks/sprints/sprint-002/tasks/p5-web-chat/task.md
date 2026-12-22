# Task: Chat screen

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

The page at `/` is a working chat: ask a question, watch the answer appear, see its sources and any warning, and stop it. Tested against text the real API sends.

## Constraints & Context

- Read `docs/web_api.md` ("Answering a question", "Other endpoints", "Errors") and `docs/lessons.md` → Web App.
- `streamChat` in `lib/chat-stream.ts` already reads and checks the stream. Use it; do not write another reader.
- No new packages. `@testing-library/user-event` and `jest-dom` are not allowed: use `fireEvent` and plain assertions.
- Nothing is stored: no `localStorage`, `sessionStorage` or cookies.
- Out of scope: serving the page from FastAPI, CSP, a dev server or proxy, sliders for the other settings, model choice, document upload, dark mode, CI, Docker. The page cannot be opened against the API until `p5-web-serve`, so do not claim that it was.

## Design

**Shared examples of the stream.** `apps/frontend-ts/tests/fixtures/answer.txt` and `refusal.txt` hold complete replies of `POST /api/chat`. A new `tests/test_web_fixtures.py` asks the API through `make_client` and `FakeServices` (`tests/api_fakes.py`) and asserts that the reply equals each file exactly. The frontend tests read the same files, so neither side can change the format alone. Create the files from the server's output, never by hand. `refusal.txt` has no sources, the refusal text, and `refusal: "low_confidence"`.

**`lib/api.ts`**: `getStatus(signal)` and `getSettings(signal)` read `GET /api/status` and `GET /api/settings`. Check only the fields the page uses, without `any` or unchecked casts. A failed or unreadable reply returns `null`.

**`lib/chat-state.ts`**: a pure reducer and types, no React.

- An exchange holds: id, question, answer text, sources, and a state: `streaming`, `done`, `stopped` or `failed`, with the refusal, validation or error that belongs to it.
- `buildHistory(exchanges, limits)` returns earlier messages for the request. Only `done` exchanges with a non-empty answer count, always as a question and answer pair. Keep the newest pairs that fit `history_items`, and cut each message to `history_item_chars`.

**`lib/use-chat.ts`**: a hook that runs `streamChat` and feeds the reducer. It gives `exchanges`, `isAnswering`, `ask`, `stop` and `clear`.

1. One answer at a time: `ask` does nothing while one is running.
2. `stop` keeps the text so far and marks the exchange `stopped`.
3. `clear` and leaving the page abort a running answer. Nothing from an aborted answer may appear afterwards.

**Components** in `components/`, each small. `app/page.tsx` only puts them together.

| Part | Behaviour |
| --- | --- |
| Question box | Enter sends, Shift+Enter adds a line, and Enter that confirms an IME suggestion does not send. Sending is off for blank or too long text. The limit is `question_chars`, counted in characters as Python does (`[...text].length`). While answering, the send button becomes **Stop** |
| Domain | A labelled select with the options from `/api/settings`. Its value is sent as `settings.domain`; no other setting is sent |
| Disclaimer | For `legal` and `medical`, always visible above the chat. Same wording as `render_domain_disclaimer` in `src/app/components.py` |
| Answer | Text only, with line breaks kept and `**bold**` shown bold. No HTML, links or images from the model, and no `dangerouslySetInnerHTML` |
| Sources | Shown as soon as they arrive: `[1]`, filename, page if there is one, score with two decimals, "OCR" if `ocr_backend` is set. The snippet opens with `<details>` |
| Refusal | `low_confidence` is labelled "Not enough evidence in your documents", so it does not look like an answer |
| Safety check | `passed: false` shows a clear warning with every message. `passed: true` with warnings shows them as a small note |
| Failure | The message, with the partial text kept and an **Ask again** button that sends the same question. `busy` reads as "wait", not as a fault |
| Status line | Model and number of chunks. Says so when the server is unreachable, the model is loading, the LLM is not reachable, or there are no documents (`chunks` is 0; add them in Streamlit for now) |
| New chat | Clears the conversation |

If `/api/settings` cannot be read, use `default`, `legal`, `medical` and the limits in `docs/web_api.md`. Status is read at start, after each answer, and every 5 seconds only while the server is unreachable or not ready.

**Accessibility.** Every control has a label and works by keyboard. Warnings and errors use `role="alert"`. Do not put the growing answer in a live region: a screen reader would read every token. Colour is never the only sign of a warning.

**Look.** Tailwind, system fonts, one readable column, usable at 360 px wide. Plain and calm: this is for lawyers and doctors. While an answer grows, follow it only if the reader is already at the bottom.

## Files in scope

`apps/frontend-ts/`: `app/page.tsx`, `app/layout.tsx`, `app/globals.css`, `components/*`, `lib/api.ts`, `lib/api-types.ts`, `lib/chat-state.ts`, `lib/use-chat.ts`, `tests/*`. Also `tests/test_web_fixtures.py`. Not `lib/chat-stream.ts` or `lib/chat-events.ts`: if they look wrong, stop and write it in `handoff.md`.

## Acceptance Criteria

- [x] `tests/test_web_fixtures.py` passes, and fails when one character of either fixture is changed.
- [x] In component tests, only `fetch` is faked. Asking a question with `answer.txt` as the reply shows the text, source, page and `0.57`. `refusal.txt` shows the refusal label.
- [x] One test each: `passed: false` shows every warning; `busy`, `unreachable` and `interrupted` each show their message, and the last keeps the partial text; **Ask again** sends the same question.
- [x] Stop: the text stays, the request's signal is aborted, and the next question works. **New chat** during an answer leaves an empty chat, also after the old stream sends more.
- [x] The body of the second request holds the first question and answer as `history`. A stopped, failed or empty answer is not in it. `buildHistory` is tested at both limits.
- [x] An answer containing `<img src="http://x.test/a">`, `![a](http://x.test/a)` and `[a](http://x.test)` creates no `img` or `a` element.
- [x] Enter, Shift+Enter, IME Enter, blank text, and 1000 and 1001 characters including an emoji are tested.
- [x] Each disclaimer, and each state of the status line, is tested.
- [x] Three deliberate breaks, one of them in Stop: the failing test output is in `handoff.md`, and the code is restored.
- [x] In `apps/frontend-ts/`: `pnpm lint`, `pnpm typecheck`, `pnpm test` and `pnpm build` exit 0. Test output has no React `act` warnings.
- [x] `git grep --untracked -nE "localStorage|sessionStorage|document\.cookie|dangerouslySetInnerHTML" -- apps/frontend-ts ":!*/pnpm-lock.yaml"` finds nothing.
- [x] No new file is over 200 lines, and `package.json` and `pnpm-lock.yaml` are unchanged.
- [x] `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

The chat screen works in a headless browser against the real API code with a fake pipeline. The review fixed eleven findings; the worst stopped the chat after 11 answers, because a limit in messages was read as a limit in pairs. See `review.md`. Not yet run with a real model: that is part of `p5-web-serve`.
