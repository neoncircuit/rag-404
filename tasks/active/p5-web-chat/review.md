# Review

**Verdict: PASS** after the fixes below, made by the reviewer under the agreed "review, then fix" workflow. `handoff.md` describes the version before these fixes, so its test names, counts and break outputs are out of date.

## Findings (fixed)

1. **The chat stopped working after 11 answers.** `history_items` counts messages, but `buildHistory` kept that many question and answer pairs. The API answers 422 to more than 20 messages, so every later question failed until New chat. The unit test expected the wrong limit.
2. The page did not follow a growing answer. The handoff did not say so.
3. A stopped answer looked like a finished one.
4. The page showed "Server unreachable" until the first reply, and "Chunks: 0" when the number was unknown.
5. Nothing showed that a question was being worked on before the first word.
6. Slow settings from the server undid a domain the user had already chosen.
7. Status requests overlapped, and were not cancelled when the page was left.
8. "Ask again" could be clicked during another answer and then did nothing.
9. Buttons had no visible style, because Tailwind removes the browser's own.
10. Missing tests: `unreachable` and `interrupted` on the page (the handoff said so), 1000 and 1001 characters with an emoji mixed in, and an old answer arriving after New chat (the test never sent one). `test_fixture_mismatch_is_detected` could not fail and was removed.
11. Exported types had no JSDoc (rule 9).

`useChat` now uses a reducer and one reference instead of six. Status and scrolling moved to `lib/use-status.ts` and `lib/use-follow.ts`, and sources to `components/SourceList.tsx`. The page tests were rewritten around one fake server (`tests/fake-server.ts`).

## Verified

- 56 frontend tests pass without `act` warnings. `lint`, `typecheck`, `build` and `python scripts/check.py` exit 0.
- Four deliberate breaks (Stop does not abort, old answers keep arriving, history twice as long, always scrolling) each made at least one test fail. Changing one character of either fixture fails `test_web_fixtures.py`.
- The built page in headless Chromium against the real API code with a fake pipeline: streaming, sources, refusal, safety warning, following and not following, Stop (server free again), New chat, and 12 questions in a row. No sideways scrolling at 360 px, no console errors, and no request to another host.
- `package.json` and `pnpm-lock.yaml` are unchanged. No file is over 200 lines.

## Residual risk

- Not run with a real model, and the page was not served with the Content-Security-Policy. Both belong to `p5-web-serve`.
- Not tried with a screen reader or a real IME.
- The pipeline's refusal text advises lowering the confidence threshold and looking at the upload panel. This page has neither yet.
