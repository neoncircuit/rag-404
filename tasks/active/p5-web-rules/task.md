# Task: Web app rules and API contract

**Sprint:** `sprint-002`
**Created:** 2026-12-22

## Goal

The project rules allow the web app, and the page and API have one written contract, so each part can be handed to a coder.

## Constraints & Context

- Planning only: no code, no new packages installed.
- James decided on 2026-12-22: Next.js, TypeScript, `apps/` split, static export served by the API.
- Settings and commands are listed in the contract. The task that builds each one adds it to `AGENTS.md` and `.env.example`, because rule 16 wants docs and code to change together.

## Acceptance Criteria

- [x] `AGENTS.md` rule 18 allows the Next.js app and nothing else; Allowed dependencies, Layout and Project conventions cover `apps/`.
- [x] `docs/web_api.md` defines every endpoint, stream event, limit and error code, and is linked from `docs/architecture.md`.
- [x] `current_sprint.md` lists the sprint's tasks in order; `todo.md` no longer repeats them.
- [x] `python scripts/check.py` exits 0.

## Status

`review`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
