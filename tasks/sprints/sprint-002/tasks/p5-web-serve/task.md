# Task: Serve the page

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

After `pnpm build`, `python -m apps.backend` serves the chat at `http://127.0.0.1:8404`, and a browser test proves that it works and that no request leaves `127.0.0.1`. This is the demo checkpoint.

## Constraints & Context

- Read `docs/web_api.md` ("Ground rules", "Request checks", "Test rules") and `docs/lessons.md` → Web App.
- The strict Content-Security-Policy stays. `'unsafe-inline'` and `'unsafe-eval'` are never the answer.
- Tests need no network, no Ollama and no built page, except the browser test, which needs the build.
- Out of scope: `make dev`, `pnpm dev`, `run.sh`, CI, Docker (`p5-dev-commands`), moving folders (`p5-backend-move`), changes to how the chat behaves.

## Design

Tried on 2026-12-23 with the real page: with these routes and this policy the chat works and the browser reports no violation.

**`apps/backend/page.py`** (new):

- `GET /` returns `out/index.html` with `Cache-Control: no-cache`, so an old page never meets new hashes. `/_next` is a `StaticFiles` mount. The icon gets its own route.
- Do not mount the whole folder at `/`: `GET /api/chat` then answers 404 instead of 405, or unknown API paths answer with an HTML page.
- `script_hashes(html)` returns the `sha256` of each inline script. Read the page with `html.parser` from the standard library. A regular expression missed a script here, because it directly follows an empty `<script src>`.
- If the page was not built, the API still starts and logs a warning. `GET /` then answers 503 in the contract's error format, with a new code `page_not_built` and the build command. Add the code to `docs/web_api.md`.

**Policy.** `apps/backend/guard.py` gets the finished policy instead of using a constant: `default-src 'self'; connect-src 'self'; script-src 'self' <hashes>; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`. Every response has it, also errors. Hashes are read once at start, so a rebuild needs a restart: say so in `AGENTS.md`.

**`create_app`** takes the folder of the built page as an argument, so tests can give it a small one of their own.

**Icon.** A small hand-made `apps/frontend-ts/app/icon.svg`. Without it the browser asks for `/favicon.ico` and logs an error.

**Refusal text.** `src/rag/pipeline.py` tells the user to lower the confidence threshold and to look at the upload panel, which the page does not have. In `query()` and `query_stream()` use one shared constant, in a module other than `pipeline.py`, which must not grow (rule 13):

> I don't have enough confidence in the retrieved context to answer this question. Try asking about something your documents state directly, or check that their text was extracted correctly.

The first sentence must not change: the refusal metric and saved results depend on it.

**Browser test.** `@playwright/test` as an exact dev dependency. Tests in `apps/frontend-ts/e2e/`, run by `pnpm e2e`; `pnpm test` must not pick them up. Only headless Chromium. Playwright starts `tests/serve_fake_page.py`: the real `create_app` and built page with a fake pipeline from `tests/api_fakes.py`, on its own port. It uses the Python in `PYTHON`, else `python`, so it also works on Windows. Playwright's reports and results are gitignored.

## Files in scope

`apps/backend/page.py` (new), `guard.py`, `main.py`, `__main__.py`, `errors.py`; `src/rag/pipeline.py` and one module for the constant; `tests/test_api_page.py` (new), `tests/serve_fake_page.py` (new), `tests/api_fakes.py`, tests that a changed signature breaks; `apps/frontend-ts/`: `app/icon.svg`, `e2e/*`, `playwright.config.ts`, `vitest.config.ts`, `eslint.config.mjs`, `package.json`, `pnpm-lock.yaml`; `.gitignore`; `docs/web_api.md`; `AGENTS.md` (Commands).

## Acceptance Criteria

Python, with a small page written by the test:

- [x] `script_hashes` is tested with a script right after an empty `<script src>`, one with attributes, one with non-ASCII text, and one with `<` and `&`. Expected hashes are worked out in the test, not copied from the output.
- [x] `/`, a file in `/_next` and the icon answer 200. `/` has `no-cache`. Every reply, also 403, 404, 405 and 503, has the same policy, without `unsafe-`.
- [x] `GET /api/chat` is 405. `/api/nope`, `/nope`, `/../package.json` and `/_next/../../package.json` (also percent-encoded) are 404 in JSON. A foreign `Host` gets 403 for `/` and `/_next` too.
- [x] Without a built page the API starts, `/api/health` is 200 and `/` is 503 `page_not_built`.
- [x] `query()` and `query_stream()` give exactly the same refusal text. `git grep -n "upload panel\|Try lowering" -- src` finds nothing. `src/rag/pipeline.py` has no more lines than before.

Browser, `pnpm e2e`:

- [x] Ask a question: the text, a source and its page appear. The first text is visible while the answer is still being written.
- [x] Stop: `/api/status` says `busy: false` within 2 seconds.
- [x] 12 questions in a row are all answered.
- [x] An answer containing `<img src="http://example.com/a">` and a script tag creates no image, and runs nothing.
- [x] Every test fails on a request to any other host, a console error, or a policy violation. Prove it: temporarily add an outside image to the page, and separately drop one hash. Show both failures in `handoff.md`, then restore.

Everything:

- [x] In `apps/frontend-ts/`: `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build` and `pnpm e2e` exit 0. `pnpm test` runs no browser test.
- [x] `python scripts/check.py` exits 0, also with `apps/frontend-ts/out` moved away.
- [x] `AGENTS.md` has the commands to install the test browser, run `pnpm e2e`, and build then start the page.
- [x] `git status --short` lists no build output, report or browser. No new file is over 200 lines.

For the reviewer, not the coder: a run with Ollama and the 1994 judgment, with a normal question, a follow-up, a refusal and Stop.

## Status

`done`

## Outcome

`python -m apps.backend` serves the chat, and it works with qwen2.5:7b and the 1994 judgment: answers with pages, a follow-up, a refusal and Stop. The review fixed seven findings; the only one a user would notice was an icon that did not load. See `review.md`.

The real run also found an older bug that is still open: after one refused question, the query rewriter keeps turning later questions into the refused one, so the chat refuses them too until New chat.
