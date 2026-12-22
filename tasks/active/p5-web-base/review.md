# Review

**Verdict: PASS** after the fixes below, made by the reviewer under the agreed "review, then fix" workflow. `handoff.md` describes the version before these fixes, so its test counts and break outputs are out of date.

## Findings (fixed)

1. **No real answer could be read.** The server names each event on the `event:` line (`apps/backend/events.py`, `docs/web_api.md`). The reader ignored that line and wanted a `type` inside the data, so the first event of every answer became an `internal` error. The tests passed because they used the same invented format.
2. When the caller left its loop early, the reader was not cancelled, so the server kept generating (rule 7).
3. Aborting while waiting gave an `interrupted` error, and events already received were still delivered after an abort (rule 6).
4. `fetch` was called as `options.fetch(...)`. Browsers refuse their own `fetch` when called that way ("Illegal invocation").
5. The `é` test split the bytes before the character, not inside it, although the handoff ticked that criterion. The byte-by-byte case did cover it.
6. `scripts/next.mjs` started `pnpm` by name, which Node cannot do on Windows, where it is `pnpm.cmd`. It now starts Next.js with Node directly.
7. `chat-stream.ts` was 230 lines (rule 13) and exported types had no JSDoc (rule 9). Event checking moved to `lib/chat-events.ts`.

`signal` and `fetch` are now optional. The tests were rewritten (19) with the server's real format.

## Verified

- The old code fails 8 of the 19 new tests; the new code passes all.
- The reader against the real API server with a fake pipeline: full answer, `busy` during an answer, server free again after leaving early and after an abort, and `invalid_request`.
- Three deliberate breaks (split characters, no cancel, continuing after an abort) each made at least one test fail.
- `pnpm install --frozen-lockfile`, `lint`, `typecheck`, `test` and `build` exit 0, and `out/index.html` exists. `typecheck` also passes in a fresh copy before any build.
- Next.js reports telemetry as disabled through `scripts/next.mjs`. The built page loads nothing from another host.
- `git status` lists no build output or `node_modules`. `python scripts/check.py`: exit 0.

## Residual risk

- Not run on Windows or in a real browser. The browser check belongs to `p5-web-serve`.
- `scripts/check.py` and CI do not run the frontend checks yet (`p5-dev-commands`).
