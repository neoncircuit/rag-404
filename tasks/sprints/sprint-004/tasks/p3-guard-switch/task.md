# Task: Switch for blocking suspicious questions

**Sprint:** `sprint-004`
**Created:** 2026-12-26

## Goal

A "Block suspicious questions" switch on the page, so the demo can show the same question with the question guard off and on, without a restart.

## Constraints & Context

- The guard exists (`src/rag/question_guard.py`). Its rules do not change.
- The switch starts as configured (`security.query.refuse_injection` or `REFUSE_INJECTION`), so the shipped default stays off (rule 4). It never writes the configuration.
- It is sent with each question, not stored on the server. Without it the server follows its configuration.
- All other safety layers and the audit log do not depend on it.
- `query()` and `query_stream()` stay at parity (rule 5). `src/rag/pipeline.py` must not grow (rule 13).
- `security.enabled: false` still wins: no switch is shown then, because it would do nothing.
- Anyone who can open the page can switch it off. Accepted, because the app listens on this computer only.

## Acceptance Criteria

- [x] `query()` and `query_stream()` accept a value per question that wins over the configuration in both directions; without it nothing changes. Tests for both paths
- [x] `POST /api/chat` and `POST /api/compare` accept `refuse_injection`; other types get 422
- [x] `GET /api/settings` reports the configured start value, or null if security is off
- [x] The page shows the switch in Chat and Compare, starting as configured, and each question uses its present position. No switch if the server does not report a value
- [x] A browser test switches it and gets a refusal, also on a 360 pixel wide page
- [x] Tried on the real model; the demo script uses it only with a question that behaved the same way every time
- [x] `docs/web_api.md`, architecture, setup guide, README and demo script are updated
- [x] `make check` and `pnpm e2e` exit 0; `src/rag/pipeline.py` is not longer than before (730 lines)

## Plan

1. Tests. 2. Guard, pipeline, API. 3. Page. 4. Real trials. 5. Docs.

## Status

`done`

## Outcome

A switch beside the Send button turns the question guard on or off per question, in Chat and Compare.
