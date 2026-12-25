# Task: Compare mode

**Sprint:** `sprint-004`
**Created:** 2026-12-25

## Goal

One question, answered by `basic` and by `full` side by side in the web app: answer, sources with page and score, and time. Both run as they were measured.

## Constraints & Context

- `full` was measured with recursive chunks, the app stores sentence chunks. So the documents are stored a second time, in a visible collection `<name>-full`. Only `./run.sh --demo` makes it.
- Off by default (rule 4): the view appears only when the open collection has such a copy with exactly the same documents.
- The settings come from `CONFIGURATIONS` in `src/eval/run_config.py`, not from a second list.
- `src/rag/pipeline.py` and `POST /api/chat` do not change. Both answers pass all safety layers and the question guard.
- One after the other, because the GPU fits one answer. Times are measured per answer.
- No route reason: the query router was not built (sprint decision).
- If the re-ranker cannot be loaded, `full` fails with a message. It must never answer under a wrong name.

## Acceptance Criteria

- [x] `POST /api/compare` answers with the exact settings of `basic` or `full`; tests compare with `CONFIGURATIONS`
- [x] Without a matching copy: status says `compare: false`, the endpoint answers 409, and the page has no Compare view. Tests for missing, different and matching copies on a real store
- [x] The page shows both answers with sources, time, refusals and warnings; Stop ends both; a changed collection clears them
- [x] The view fits a 360 pixel wide page (browser test)
- [x] `./run.sh --demo` makes the copy and warms up `full`; a failure there is a warning, not "NOT ready"
- [x] Tried on the real model with the demo questions; the demo script gets a step only with a question that worked every time
- [x] `docs/web_api.md`, architecture, setup guide, README and demo script are updated
- [x] `make check` and `pnpm e2e` exit 0

## Plan

1. API: copy, endpoint, status field. 2. Page. 3. Prepare script. 4. Real trials. 5. Docs.

## Status

`done`

## Outcome

The page has a Compare view while the demo collection is open.
