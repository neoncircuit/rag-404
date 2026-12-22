# Handoff: p5-web-base

## Files changed

- `apps/frontend-ts/` — hand-written Next.js project, stream types, stream reader, Vitest tests, static page, and telemetry wrapper.
- `.gitignore` — added frontend build and dependency ignore entries.
- `AGENTS.md` — added frontend lint, typecheck, test, and build commands.
- `tasks/active/p5-web-base/notes.md` — implementation observations.
- `tasks/active/p5-web-base/handoff.md` — this handoff.

## How to verify

Frontend frozen install:

```bash
cd apps/frontend-ts
pnpm install --frozen-lockfile
```

Frontend lint:

```bash
cd apps/frontend-ts
pnpm lint
```

Frontend typecheck:

```bash
cd apps/frontend-ts
pnpm typecheck
```

Frontend tests:

```bash
cd apps/frontend-ts
pnpm test
```

Frontend static build:

```bash
cd apps/frontend-ts
pnpm build
```

Repository checks:

```bash
PATH="$PWD/.venv/bin:$PATH" python scripts/check.py
```

External-URL grep:

```bash
git grep -nE "https?://" -- apps/frontend-ts ':!apps/frontend-ts/pnpm-lock.yaml'
```

Housekeeping:

```bash
find . -maxdepth 3 \( -name node_modules -o -name pyvenv.cfg -o -name package.json -o -name package-lock.json -o -name yarn.lock \) -not -path "./.git/*" -not -path "./.venv/*" -not -path "*/node_modules/*"
git status --short
```

## Acceptance criteria

- [x] `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm typecheck`, `pnpm test`, and `pnpm build` exit 0; `out/index.html` exists.
- [x] One test feeds the full answer whole, byte-by-byte, and split across the UTF-8 encoding of `é`; all three produce identical events.
- [x] Tests cover non-200 errors, fetch failure, connection break, interrupted streams, abort cancellation, terminal cancellation, and invalid/incomplete event data.
- [x] A token containing blank lines and `event: done` is read as plain text.
- [x] Two intentional break-and-restore checks were run and restored.
- [x] `git grep -nE "https?://" -- apps/frontend-ts ':!apps/frontend-ts/pnpm-lock.yaml'` produced no matches.
- [x] `git status --short` lists no build output or `node_modules`.
- [x] `python scripts/check.py` exits 0: all 3 repository checks passed, with 596 tests passing and 14 integration tests deselected.

## Intentional break 1: streaming UTF-8 decoding

Changed `decoder.decode(result.value, { stream: true })` to `decoder.decode(result.value)` so byte-by-byte chunks lost split multibyte characters.

Failing output:

```text
 FAIL  tests/chat-stream.test.ts > streamChat > reads identical events whole, byte-by-byte, and across split é
AssertionError: expected [ { type: 'token', …(1) }, …(1) ] to deeply equal [ { type: 'token', …(1) }, …(1) ]

- Expected
+ Received
@@ -1,8 +1,8 @@
  [
    {
-     "text": "Première décision: café
+     "text": "Premi��re d��cision: caf��

  Second line event: done",
      "type": "token",
    },

Test Files  1 failed
Tests       1 failed | 10 passed
```

The streaming decoder call was restored.

## Intentional break 2: terminal reader cancellation

Removed `cancelReader = true` from the `done`/`error` terminal-event branch.

Failing output:

```text
 FAIL  tests/chat-stream.test.ts > streamChat > terminal events cancel the reader
AssertionError: expected false to be true

- Expected
+ Received

- true
+ false

Test Files  1 failed
Tests       1 failed | 10 passed
```

Terminal cancellation was restored.

## Housekeeping output

```text
./apps/frontend-ts/node_modules
./apps/frontend-ts/package.json
--- git status --short ---
 M .gitignore
 M AGENTS.md
?? apps/frontend-ts/
```

The virtualenv is at `.venv/`; the repository-root `find` command excludes it by the task-specified rule. No misplaced package, lockfile, virtualenv, or build output was found.

## Not run / deviations

- None. No out-of-scope chat components, API calls from the page, FastAPI serving, CSP, dev-command, CI, or Docker work was added.
