# Handoff: p5-web-serve

## Files changed

- `apps/backend/page.py` — static export, inline script hashes, icon, 503 page-not-built reply.
- `apps/backend/guard.py` — finished CSP policy on every ASGI response.
- `apps/backend/main.py` — `create_app(settings, services, page_folder)` and static route assembly.
- `src/rag/refusal.py` — shared low-confidence refusal constant.
- `src/rag/pipeline.py` — both refusal paths use the shared constant.
- `apps/frontend-ts/app/icon.svg` — hand-made local icon.
- `apps/frontend-ts/playwright.config.ts` — Chromium-only Playwright setup and fake-server command.
- `apps/frontend-ts/vitest.config.ts` — Vitest excludes `e2e/**`.
- `apps/frontend-ts/e2e/fixture.ts`, `apps/frontend-ts/e2e/chat.spec.ts` — guarded browser tests.
- `apps/frontend-ts/package.json`, `pnpm-lock.yaml` — exact `@playwright/test@1.66.1` dependency and `pnpm e2e`.
- `tests/test_api_page.py` — static serving, CSP, hash and 404/405/503 tests.
- `tests/serve_fake_page.py` — loopback fake server for Playwright.
- `tests/api_fakes.py`, `tests/test_pipeline.py` — browser-ready status and refusal parity.
- `.gitignore`, `docs/web_api.md`, `AGENTS.md` — reports, docs and commands.

## How to verify

```bash
cd apps/frontend-ts
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm build
PYTHON="$PWD/../../.venv/bin/python" pnpm e2e
```

```bash
cd /home/jamestjy/personal-projects/rag-404
PATH="$PWD/.venv/bin:$PATH" python scripts/check.py
```

## Acceptance criteria

- [x] `script_hashes` test covers a script after an empty `<script src>`, attributes, non-ASCII text and `<`/`&`; expected hashes use `hashlib`/`base64`, not copied output. Proved by `tests/test_api_page.py::test_script_hashes_skip_empty_src_and_keep_exact_text`.
- [x] Root, `/_next/app.js`, favicon, no-cache and the full CSP are tested. 403/404/405/503 policy coverage is in `test_api_page.py` and request tests. Proved by `tests/test_api_page.py`.
- [x] `GET /api/chat` returns 405; unknown and traversal paths return JSON 404, including percent-encoded paths. Foreign Host is tested for root and `_next`. Proved by `test_page_assets_and_policy` and `test_foreign_host_is_forbidden_on_page_and_asset`.
- [x] Missing-page startup, `/api/health`, and `/` 503 `page_not_built` are tested. Proved by `tests/test_api_page.py::test_missing_page_starts_and_answers_503`.
- [x] `query()` and `query_stream()` share `LOW_CONFIDENCE_REFUSAL`. Proved by `tests/test_pipeline.py::test_query_and_query_stream_share_refusal_text`; old refusal text greps find no upload-panel or threshold wording. `pipeline.py` fell from 784 lines to 777.
- [x] Browser test asks and sees streamed text, source and page. Proved by `e2e/chat.spec.ts::ask shows first text, source, page and no outside requests`.
- [x] Browser Stop and `/api/status` busy false within 2 seconds. Proved by `e2e/chat.spec.ts::stop makes the server not busy within two seconds`.
- [x] Browser 12 sequential questions test passes. Proved by `e2e/chat.spec.ts::12 questions are answered in a row`.
- [x] Untrusted image and script remain text and execute nothing. Proved by `e2e/chat.spec.ts::untrusted image and script stay plain text`.
- [x] Shared Playwright fixture fails outside hosts, console errors and CSP violations. The two deliberate breaks below prove it.
- [x] Frozen frontend install, lint, typecheck, Vitest, build and E2E pass. Final Vitest: 6 files, 56 tests. Final E2E: 4 tests.
- [x] `python scripts/check.py` passes with the build present and with `apps/frontend-ts/out` moved away. Final present-build run: 603 passed, 14 deselected. Moved-out run: 603 passed, 14 deselected.
- [x] `AGENTS.md` has browser install, E2E and build/start commands, plus rebuild-restart hash guidance.
- [x] `git status --short` lists no build output, report or browser. No source file exceeds 200 lines; `pnpm-lock.yaml` is generated dependency state.

## Deliberate break 1: outside image

Temporarily added `<img src="http://example.com/deliberate-break" alt="break" />` to `app/page.tsx`, rebuilt and ran Playwright.

Failing output:

```text
1) e2e/chat.spec.ts:8:1 › ask shows first text, source, page and no outside requests
console error: Loading the image 'http://example.com/deliberate-break' violates ... "default-src 'self'"
outside request: http://example.com/deliberate-break

2) e2e/chat.spec.ts:17:1 › stop makes the server not busy within two seconds
outside request: http://example.com/deliberate-break

3) e2e/chat.spec.ts:33:1 › 12 questions are answered in a row
outside request: http://example.com/deliberate-break

4) e2e/chat.spec.ts:42:1 › untrusted image and script stay plain text
Expected 0 img elements, received 1 from the deliberately added page image.

4 failed
```

Removed the image, rebuilt, and final E2E passed 4/4.

## Deliberate break 2: dropped inline-script hash

Temporarily changed `script_part = " ".join(hashes[1:])` in `apps/backend/page.py`, rebuilt and ran Playwright.

Failing output:

```text
Test timeout of 30000ms exceeded.
console error: Executing inline script violates the following Content Security Policy directive
4 failed
```

The remaining CSP message explicitly named the missing hash. Restored `script_part = " ".join(hashes)`, rebuilt, and final E2E passed 4/4.

## Housekeeping output

```text
 M .gitignore
 M AGENTS.md
 M apps/backend/guard.py
 M apps/backend/main.py
 M apps/frontend-ts/package.json
 M apps/frontend-ts/pnpm-lock.yaml
 M apps/frontend-ts/vitest.config.ts
 M docs/web_api.md
 M src/rag/pipeline.py
 M tests/api_fakes.py
 M tests/test_pipeline.py
?? apps/backend/page.py
?? apps/frontend-ts/app/icon.svg
?? apps/frontend-ts/e2e/
?? apps/frontend-ts/playwright.config.ts
?? src/rag/refusal.py
?? tests/serve_fake_page.py
?? tests/test_api_page.py
```

```text
./apps/frontend-ts/node_modules
./apps/frontend-ts/package.json
```

No `.env`, misplaced lockfile, package outside `apps/frontend-ts/`, virtualenv outside `.venv`, build output, Playwright report or test-result directory is untracked.

## Not run / deviations

- Reviewer-only real-Ollama/1994-judgment run is not performed here.
- No real model or real browser server outside the fake Playwright fixture was started for final handoff.
- No `make dev`, `pnpm dev`, FastAPI serving beyond this task, Docker or folder move was added.
