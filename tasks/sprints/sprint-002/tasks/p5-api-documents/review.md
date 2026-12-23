# Review — p5-api-documents

**Verdict: PASS** (after seven fixes made during the review)

## Findings, all fixed in this diff

1. **Long documents could not be added, and adding one again lost the old copy.** Chroma accepts at most 5,461 chunks per call (a PDF of about 550 pages). The limit is older than this task, but now the old copy was deleted first. Chunks are stored in parts. 6,000 chunks: refused before, stored in 4.7 s now.
2. **An upload cancelled before a thread was free blocked the app until a restart** (criterion: the lock is always free afterwards). The work was dropped, so nobody released the lock or deleted the file. The work is now protected from the cancellation; same for preview and delete.
3. **The list could send a full path** (`docs/web_api.md`: paths are never sent). Documents added by a script have only their path as name. The API sends the last part.
4. **The list waited until the models were loaded** (2.8 s in a 3 s test load; longer for real models). The store has its own lock now.
5. **The log no longer said why the language model failed**, also for questions. The reason is back for questions. For documents the log has the type of the error and the place in the code, but no message, because that can contain a name or path.
6. **The test "failed embedding keeps the old copy" could not fail**: the second file had other content and so another id. It uses the same content now.
7. **The keyword index did not notice changes by another program**, such as Streamlit next to the API. The number of chunks is part of the check now.

New tests cover findings 1 to 5 and 7, and a browser that disconnects halfway through a file.

## Checked by the reviewer

- `check.py` exit 0, 707 passed; frontend lint, types, 139 tests and build; `pnpm e2e` 6 passed.
- Real run with a temporary store, qwen2.5:7b and the sample judgment: list 0.01 s after the start, preview, add (118 chunks, 2.6 s), the same file under another name (still one document), question answered with sources, delete refused with 409 during the answer, delete, 404 on the second delete, question refused after.
- A 12 MB PDF arrived whole through the live page's server.
- No file name or temporary path in the API log, no temporary files left. The project's own store still has 0 chunks.

## Remaining risk

- Streamlit was not run again by the reviewer; the coder ran it with Streamlit's test tool, not in a browser. It uses the same `ingest()` and store.
- If storing fails halfway (for example a full disk), the old copy is already deleted. The file must then be added again.
- If another program replaces documents and the number of chunks stays the same, hybrid search (off by default) sees it only after the next change or a restart.
- Windows and macOS are checked only by CI after the push.
