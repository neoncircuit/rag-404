# Task: Add, preview, list and delete documents in the page

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

A user can add documents, look at the extracted text first, see what is stored and delete it, all in the web page. Streamlit is no longer needed for daily use.

## Constraints & Context

- **Start only when `p5-api-documents` is archived in `tasks/sprints/sprint-002/tasks/`.** Read its `handoff.md` and `review.md`: where they differ from this file, `docs/web_api.md` decides.
- Read `AGENTS.md`, `docs/web_api.md`, then this file.
- **No copies of the repo or of `.venv`**, and no worktrees.
- Page only, plus the browser test server and docs. No change in `src/` or in the behaviour of `api/`. If the API needs a change, stop and write it in `handoff.md`.
- No summaries, collections, model choice or settings; those come in `p5-web-library`. No new dependencies.
- Only the look may be stored in `localStorage`. File names, texts and previews stay in memory.
- Colours only through the variables of `p5-web-theme`. Never read or print `.env`. Never touch James' files in `data/` and `models/`: trials use a temporary store and port 8416. Stop only processes you started, by process id.

### Facts from reading the code

1. The page is one static route, and the conversation lives in memory. A second route would lose it, so documents are a section of the same page.
2. The API does one job at a time and answers 409 `busy` at once. Preview, add and delete all count as jobs, so the page must run them one after another.
3. If a file is too large, the API may close the connection before the browser has sent everything; the browser then reports a network error instead of 413. So check size and type in the page first, with the limits from `GET /api/settings`.
4. An add cannot be stopped halfway: leaving the page does not cancel it.
5. `useStatus(isAnswering)` reads the status again when its argument turns false. Use the same way after document jobs, so the chunk count is right.

## Design

**Place.** A "Documents" section between the header and the conversation, opened and closed by one button that shows the number of documents, for example "Documents (3)". It is closed at first, but opens by itself once when the store is empty. The status line then says "No documents yet. Add one under Documents."

**Adding**
- A labelled file field for several files, limited to the types from the settings. A line below names the types and the size limit.
- Chosen files appear in a list, each with its name, size and a state: ready, waiting, adding, added ("118 chunks"), or failed with the reason. Files of a wrong type or size are marked failed at once and never sent.
- "Add" sends all ready files, one after another. A failed file does not stop the others. A file can be taken off the list before it is sent, and a failed one can be tried again.
- "Preview" on a file shows the number of characters, pages, the quality message and the first 2,000 characters as plain text in a box that scrolls. A `warning` or `critical` quality uses the warning colours. A file can be added without a preview.

**Stored documents**
- One line per document: name, type, number of chunks and "Delete".
- "Delete" asks once in the same line, with "Delete" and "Cancel", and names the document. No browser dialog. The question also says that answers already shown stay until "New chat".
- The list is read when the page opens and after each add and delete. If it cannot be read, say so and offer "Try again"; never show an empty list instead.

**Together with the chat**
- While an answer is being written, preview, add and delete are off. While a document job runs, Send is off and a line says why. Typing stays possible.
- 409 `busy` (for example from a second tab) shows "The app is busy. Try again in a moment." and keeps the file on the list.
- Changing the list never moves the reader in the conversation.

**Code.** Requests and reply checks in `lib/documents-api.ts`, states in a hook `lib/use-documents.ts`, components in `components/`. Check every reply before use, as `lib/api.ts` does. Send the name as `X-Filename: encodeURIComponent(name)`; a name that cannot be encoded is a failed file, not a crash.

## Acceptance Criteria

Write tests first.

- [x] Unit tests: reply checks; damaged or missing replies give an error text, never a crash or an empty list
- [x] Unit tests for the queue: files are sent one at a time and in order; one failure does not stop the rest; wrong type and size are never sent; try again and take off the list work
- [x] Unit tests: names with umlauts, Chinese characters, `%` and `#` arrive unchanged after decoding; file names and previews with markup are shown as text
- [x] Unit tests: chat and document jobs block each other as described; 409 keeps the file; delete needs the second click and can be cancelled
- [x] Nothing about documents is in `localStorage` or `sessionStorage`
- [x] Browser test with the real API and a fake store: preview, add two files, see both in the list, ask a question, delete one with the keyboard only. The existing check for outside requests, console errors and policy violations passes
- [x] Browser test: with an empty store, the section is open and the status line names it
- [x] At 360 px, with a very long file name, nothing overlaps or scrolls sideways in all five schemes. Screenshots of the section with every file state in Night shift dark and Case file light were looked at; the folder is named in `notes.md`
- [x] Screen readers get each file's state change (a `status` region), and focus is not lost after add, take off, delete and cancel
- [x] Real run with a temporary store and the real models, on the built page: preview and add the sample judgment, ask a question about it, see its sources, delete it, ask again and get "404: answer not found"
- [x] The same add in `make dev` with a file of more than 10 MB (made for the test, in a temporary folder)
- [x] `README.md`, `AGENTS.md` and `docs/setup_guide.md` no longer say that Streamlit is needed to add documents; they say what it is still used for (summaries, collections, model choice)
- [x] `make check` and `pnpm e2e` exit 0

## Plan

1. Requests and reply checks, then the hook with the queue.
2. The section, then blocking between chat and documents.
3. Browser tests; extend `tests/serve_fake_page.py` with a fake store.
4. Real runs, screenshots, docs.

If something does not work as described here, stop and write it in `handoff.md` instead of changing the design.

## Status

`done`

## Outcome

Documents can be previewed, added, listed and deleted in the web page. Streamlit is only needed for summaries, collections and model choice. Built and reviewed in one Claude Code session at the request of James, not by a separate coder.
