# Task: Never act on another collection than the page shows

**Sprint:** `sprint-002`
**Created:** 2026-12-24

## Goal

A question, summary, upload or deletion never happens in another collection than the one on the screen. The page gets ready by itself when Ollama starts after the app.

## Constraints & Context

- Added at the end of the sprint while James was away; he asked for whatever is necessary. Both gaps were residual risks in the reviews of `p5-web-library` and `p5-retire-streamlit`.
- Planned, built and reviewed in one Claude Code session.
- After a restart the API opens `default`. A page that still shows `client-b` could send earlier messages about client B, add a file of client B to `default`, or delete a document there: the same file has the same id in every collection.
- The check must happen while the job lock is held, or a switch could come in between.

## Design

- The page sends the collection it shows in `X-Collection`. The server compares it under the lock and answers 409 `collection_changed`. The page then reads the status, as after every job, and shows the open collection.
- The status names the collection also while the models are not ready.
- The warm-up thread waits for Ollama. Other failures are not repeated, because waiting does not install a model.

## Acceptance Criteria

- [x] API tests: question, summary, upload and deletion are refused for another collection, change nothing and free the lock
- [x] Unit test: the page sends the name, stops the upload queue, and after the refusal asks again without earlier messages
- [x] Browser test: a file is not added to a collection that another tab opened
- [x] Unit tests: the warm-up waits for Ollama, ends with the server, and does not repeat other failures
- [x] Real trial: Ollama address answers later, and the page gets ready without a question; a restart of the API is caught
- [x] `docs/web_api.md` matches; `make check` and `pnpm e2e` exit 0

## Status

`done`
