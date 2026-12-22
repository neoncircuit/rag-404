# Review

**Verdict: PASS** after the fixes below, made by the reviewer under the agreed "review, then fix" workflow. `handoff.md` describes the version before these fixes, so its test names, counts and break outputs are out of date.

## Findings (fixed)

1. **The icon did not load.** The page links to `/icon.svg`, but only `/favicon.ico` was served, so browsers got a 404. The browser tests could not see it, because headless Chromium does not load icons. `/icon.svg` is now served from the build, and a browser test follows the page's own link.
2. The handoff marked these criteria as passed, but the tests covered only part of them:
   - The policy was not checked on 503 replies, and on 403 only its presence. Most of its directives were never compared. Tests now compare the whole policy.
   - The first text was never shown to appear before the end of the answer.
   - The Stop test could pass without Stop: the fake answer ended by itself after 1 second. It is now endless.
   - The 12 answers all had the same text. Each now names its question.
3. The browser guard ignored uncaught page errors and allowed other ports and `localhost`.
4. The Playwright start command used `PYTHONPATH=. …`, which does not work on Windows (required by the task).
5. The policy was written out twice, and `install_page_routes` returned a value nobody used. `page.py` lacked docstrings in the project's format.
6. ESLint also read Playwright's results folder and crashed when both ran at the same time.
7. `docs/web_api.md` still said that nothing in it exists.

## Verified

- `pnpm install --frozen-lockfile`, `lint`, `typecheck`, `test` (56), `build`, `e2e` (4) and `python scripts/check.py` (616 tests) exit 0. The API tests also pass with `out/` moved away.
- Deliberate breaks: dropping one hash fails all 4 browser tests, and removing the icon route fails 1. The outside image was tried by the coder only, before the guard was made stricter.
- `pipeline.py` is 7 lines shorter. Both paths use one refusal constant.
- **Real model** (qwen2.5:7b, the 1994 judgment, separate database): an answer with pages, a follow-up, a refusal, and Stop (server free again within 0.2 s). First words after 0.8 to 2.3 s, or 18 s for the first question after a cold start. No console errors, no request to another host, and the server was only connected to Ollama on 127.0.0.1. Whether the legal answers are correct was not checked.

## Found, not fixed: a refusal blocks the chat

After one refused question, later questions are refused too, until New chat. The query rewriter turned both later questions into the refused one ("What is the boiling point of tungsten in kelvin?"), including a question that had been answered at the start of the same chat. With the refused turn left out of the history, the question was searched and answered normally.

It is older than this task, and changing how the chat behaves is out of its scope. Suggested fix: leave refused turns out of the history, with a test that asks a normal question after a refusal. Check Streamlit for the same problem, because it uses the same rewriter.

## Residual risk

- Not run on Windows, or in a browser other than headless Chromium.
- The browser tests are not in CI yet (`p5-dev-commands`).
