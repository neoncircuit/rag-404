# Task: Edit a question and delete any chat from the list

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

A question in a chat can be changed and asked again, and every chat in the list has its own delete button.

## Constraints & Context

- James asked for both during a live run (2026-12-30): deleting existed, but only under the open chat, so it was missed.
- An edited question takes the place of the old one. Its answer and everything after it go, because later answers were based on it. The page says how much before that happens.
- Editing is in place, so text already typed in the question box stays.
- Page only. No change to the API, the search or the model. Chats are still never saved.
- Not for summaries, and not in the Compare view.

## Acceptance Criteria

- [x] Edit, change, send: the old question, its answer and later ones are gone, and the request carries only the messages before it (unit and browser test).
- [x] The page says what will be removed. Cancel and Escape change nothing.
- [x] A chat named after its first question follows an edit of that question; a name given by the user stays.
- [x] No edit can be sent while an answer is written or another collection is open.
- [x] Every chat in the list can be deleted, after one question, without opening it. The others stay as they are.
- [x] Works with the keyboard and on a 360 pixel wide page. Tried on the real app.
- [x] Docs and demo script updated. `make check`, build and browser tests pass.

## Status

`done`

## Outcome

Built. Tried with the real model on a wide and a narrow page.
