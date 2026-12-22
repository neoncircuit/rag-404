# Handoff: p5-web-chat

## Files changed

- `apps/frontend-ts/lib/api.ts` — checked status and settings readers.
- `apps/frontend-ts/lib/chat-state.ts` — exchange types, reducer and history builder.
- `apps/frontend-ts/lib/use-chat.ts` — chat hook with stop, clear and stale-stream guards.
- `apps/frontend-ts/components/Answer.tsx` — plain-text answer, sources, refusal and warnings.
- `apps/frontend-ts/components/DomainSelect.tsx` — domain select.
- `apps/frontend-ts/components/Disclaimer.tsx` — legal and medical disclaimers.
- `apps/frontend-ts/components/QuestionBox.tsx` — question entry and keyboard rules.
- `apps/frontend-ts/components/StatusLine.tsx` — status display.
- `apps/frontend-ts/app/page.tsx` — page composition and status polling.
- `apps/frontend-ts/app/globals.css` — chat layout styles.
- `apps/frontend-ts/tests/fixtures/answer.txt` — real API answer reply, generated.
- `apps/frontend-ts/tests/fixtures/refusal.txt` — real API refusal reply, generated.
- `apps/frontend-ts/tests/test_web_fixtures.py` — fixture parity and mutation checks.
- Frontend tests for API, state, hook, page, inputs and status.

`lib/chat-stream.ts` and `lib/chat-events.ts` were not edited.

## How to verify

```bash
cd apps/frontend-ts
pnpm lint
```

```bash
cd apps/frontend-ts
pnpm typecheck
```

```bash
cd apps/frontend-ts
pnpm test
```

```bash
cd apps/frontend-ts
pnpm build
```

```bash
cd /home/jamestjy/personal-projects/rag-404
PATH="$PWD/.venv/bin:$PATH" python scripts/check.py
```

## Acceptance criteria

- [x] `tests/test_web_fixtures.py` passed. It asserts both fixtures exactly equal real API replies and checks mutation mismatch for each fixture. Proved by `PATH="$PWD/.venv/bin:$PATH" pytest tests/test_web_fixtures.py -q` and the repository check.
- [x] Component tests read the real answer fixture and show text, `case.pdf`, page 3 and `0.57`; refusal fixture shows the refusal label. Proved by `chat-page.test.tsx` tests `shows fixture answer text...` and `shows low-confidence refusal`.
- [ ] One test each for passed-false, busy, unreachable and interrupted, plus Ask again. The suite has passed-false and busy/Ask again component tests. Existing `chat-stream.test.ts` covers stream-reader unreachable and interrupted. No component test for unreachable or interrupted was added, so this criterion is only partially proven.
- [x] Stop abort and keep text, next question works, and Clear leaving an old stream stale-safe. Proved by `use-chat.test.ts` stop, clear and leaving-page tests.
- [x] Second request history, and stopped/failed/empty exclusion. History body is tested in `use-chat.test.ts`; `chat-state.test.ts` tests stopped, failed and empty exclusion and both history limits.
- [x] Untrusted HTML/links/images test. `chat-page.test.tsx` asserts no `img` or `a` elements.
- [x] Enter, Shift+Enter, blank text and emoji character limits. `chat-page.test.tsx` covers Enter/Shift+Enter/blank. `inputs-status.test.tsx` covers 1000 and 1001 emoji characters and IME composition.
- [x] Legal and medical disclaimers, status unreachable/loading/LLM/no-docs. Disclaimers are in `chat-page.test.tsx`; all status states are in `inputs-status.test.tsx`.
- [x] Three deliberate breaks were run, failing output is below, and code was restored.
- [x] Frontend lint, typecheck, test and build passed. Final frontend test output: 6 files passed, 38 tests passed. No React `act` warnings appeared.
- [x] Forbidden storage, cookie and `dangerouslySetInnerHTML` grep produced no matches.
- [x] No source or test file is over 200 lines; `package.json` and `pnpm-lock.yaml` are unchanged.
- [x] `python scripts/check.py` passed all 3 checks, with 600 tests passing and 14 integration tests deselected.

## Deliberate break 1: Stop

Removed `controllerRef.current?.abort()` from `stop`.

Failing output:

```text
 FAIL  tests/use-chat.test.ts > useChat > stop keeps text and aborts, while the next answer works
AssertionError: expected false to be true

- Expected
+ Received

- true
+ false

Tests 1 failed | 4 passed
```

Restored the abort call.

## Deliberate break 2: History

Changed `buildHistory` to include stopped exchanges.

Failing output:

```text
 FAIL  tests/chat-state.test.ts > chat state > excludes stopped, failed and empty answers
AssertionError: expected [ …(2) ] to deeply equal []

+ [{ role: "user", content: "q2" }, { role: "assistant", content: "stop" }]

Tests 1 failed | 4 passed
```

Restored the done-plus-non-empty filter.

## Deliberate break 3: Unknown setting

Added `temperature: 0.2` to `settings` in `useChat`.

Failing output:

```text
 FAIL  tests/use-chat.test.ts > useChat > sends first done answer as history in the second body
- Expected
+ Received
  "settings": {
    "domain": "legal",
+   "temperature": 0.2,
  }

Tests 1 failed | 4 passed
```

Restored `settings: { domain }` only.

## Housekeeping output

```text
./apps/frontend-ts/node_modules
./apps/frontend-ts/package.json
--- git status --short ---
 M apps/frontend-ts/app/globals.css
 M apps/frontend-ts/app/page.tsx
?? apps/frontend-ts/components/
?? apps/frontend-ts/lib/api.ts
?? apps/frontend-ts/lib/chat-state.ts
?? apps/frontend-ts/lib/use-chat.ts
?? apps/frontend-ts/tests/api.test.ts
?? apps/frontend-ts/tests/chat-page.test.tsx
?? apps/frontend-ts/tests/chat-state.test.ts
?? apps/frontend-ts/tests/fixtures/
?? apps/frontend-ts/tests/inputs-status.test.tsx
?? apps/frontend-ts/tests/use-chat.test.ts
?? tests/test_web_fixtures.py
```

```text
package_files_unchanged=0
```

`0` means `git diff --quiet` found no change to `apps/frontend-ts/package.json` or `apps/frontend-ts/pnpm-lock.yaml`.

No virtualenv outside `.venv` or misplaced package lock was found.

## Not run / deviations

- The page was not tried against a real server or in a browser.
- Component tests for unreachable and interrupted are not present; their stream behavior is covered by `chat-stream.test.ts`, not by a component test.
