# Task: Page setup and answer stream reader

**Sprint:** `sprint-002`
**Created:** 2026-12-22

## Goal

A Next.js project in `apps/frontend-ts/` that lints, type-checks, tests and builds to static files, with a tested function that reads the answer stream. No chat screen yet.

## Constraints & Context

- The stream format is in `docs/web_api.md`, sections "Answering a question" and "Errors".
- Only the packages allowed in `AGENTS.md`. pnpm only, and commit `pnpm-lock.yaml`.
- Nothing may load from another host: no `next/font/google`, no CDN, system fonts only.
- Out of scope: chat components, calling the API from the page, serving the page from FastAPI, CSP, `make dev`, CI, Docker.

## Design

**Versions**, tried together on 2026-12-22 (install, lint, types, test and static build all pass):

| Package | Version |
| --- | --- |
| `next`, `eslint-config-next` | 16.5.3 |
| `react`, `react-dom` | 19.3.1 |
| `typescript` | `~6.0.0`. Not 7: the lint rules crash on it |
| `eslint` | `^9`. Not 10: several lint plugins do not support it |
| `tailwindcss`, `@tailwindcss/postcss` | 4.3.5 |
| `vitest`, `jsdom`, `@testing-library/react` | 5.1.2, 31.3.0, 16.3.3 |
| `@types/node`, `@types/react`, `@types/react-dom` | `^24`, `^19`, `^19` |

**Setup.** Write the files by hand; do not run `create-next-app`. `next.config.ts` has `output: "export"` and `images: { unoptimized: true }`. TypeScript has `strict` and `noUncheckedIndexedAccess`. Scripts: `lint`, `typecheck`, `test` (`vitest run`), `build`. `lint`, `typecheck` and `test` must work on a fresh clone before any build.

**Telemetry.** The `build` script must switch Next.js telemetry off on Windows too, so do not write `VAR=1 next build`. Setting `process.env.NEXT_TELEMETRY_DISABLED` in `next.config.ts` may be too late: check it, and otherwise use a small `scripts/next.mjs` that sets it and starts Next.js.

**`lib/api-types.ts`**: types for the request, `Source`, and `ChatEvent`, a union told apart by `type`: `sources`, `token`, `done`, `error`.

**`lib/chat-stream.ts`**: `async function* streamChat(request, options)` yields `ChatEvent`. `options` holds an `AbortSignal` and a replaceable `fetch`.

1. POST to `/api/chat` and read `response.body` with one streaming `TextDecoder`.
2. Collect text until a blank line ends an event. Never assume one chunk is one event.
3. A reply that is not 200 becomes one `error` event with the code and message from its JSON. If the JSON is unusable, the code is `internal`.
4. If `fetch` fails, or the connection breaks, yield `error` with code `unreachable`.
5. If the stream ends without `done` or `error`, yield `error` with code `interrupted`.
6. If the caller aborts, end without an event.
7. Always cancel the reader when leaving early, so the server stops generating.
8. Data that is not valid JSON or lacks its fields becomes `error` with code `internal`. Never use `any` or an unchecked cast.

## Files in scope

`apps/frontend-ts/*` (new), `.gitignore` (`node_modules`, `.next`, `out`, `next-env.d.ts`, `*.tsbuildinfo` under `apps/frontend-ts/`), `AGENTS.md` (Commands).

## Acceptance Criteria

Run in `apps/frontend-ts/`.

- [x] `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm typecheck`, `pnpm test` and `pnpm build` exit 0, and `out/index.html` exists.
- [x] One test feeds the same full answer whole, one byte at a time, and split in the middle of `é`. All three give identical events.
- [x] One test each for rules 3 to 8. The tests for rules 6 and 7 check that the reader was cancelled.
- [x] An answer containing blank lines and the text `event: done` is read as plain text.
- [x] For two features you choose, break the code on purpose, show the failing test in `handoff.md`, then restore it.
- [x] `git grep -nE "https?://" -- apps/frontend-ts ":!apps/frontend-ts/pnpm-lock.yaml"` finds nothing that a page or build would load.
- [x] `git status --short` lists no build output or `node_modules`.
- [x] `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

The frontend project builds to static files, and `streamChat` reads the API's answer stream. The review found that the first version could not read any real answer: its tests used an invented event format. Seven problems were fixed and the tests rewritten; see `review.md`. Lesson: tests of a format must use what the other side really sends.
