# Task: Chat dashboard with several chats

**Sprint:** `sprint-005`
**Created:** 2026-12-27

## Goal

The page looks like a chat app: a sidebar with several chats, the conversation in the middle, documents and settings in a side panel. Answers do not change.

## Constraints & Context

- James approved a mockup on 2026-12-27: Night shift colours, chats named after the first question, a chat belongs to one collection, "Block suspicious questions" stays beside Send, a menu button on a narrow screen.
- Chats stay in the memory of the page and are gone after a reload, as before (`docs/web_api.md`, ground rule 5). Saving them is not part of this task.
- Page only. No change to `api/` or `src/`, no new dependency, no request to another host.
- The server writes one answer at a time and has one collection open, for all chats.

## Acceptance Criteria

- [x] Several chats can be started, opened, renamed and deleted (after one question). An unused new chat is not listed
- [x] An answer goes on in its own chat while another one is on the screen, and never appears in the wrong one
- [x] Only messages of the same chat are sent as history. Opening a chat of another collection opens that collection; if that is not possible, the chat can be read but not continued
- [x] Opening another collection under Documents shows a new chat if the open chat belongs to a different one
- [x] Documents and Settings open in a side panel; below 1024 pixels the panel takes the place of the conversation, and below 768 pixels the sidebar is behind a menu button
- [x] Nothing about a chat is written to browser storage
- [x] The page fits 360 pixels in all five schemes; everything works with the keyboard
- [x] Demo script, `docs/web_api.md` and other texts name the new places. The demo steps are walked on the real model
- [x] `make check`, `pnpm build` and `pnpm e2e` exit 0

## Plan

1. Failing tests. 2. `use-chats`. 3. Sidebar, top bar, panel. 4. Browser tests. 5. Docs, demo walk, review.

## Status

`done`

## Outcome

The page is a chat dashboard with several chats in a sidebar and a side panel for documents and settings. Answers and the API did not change.
