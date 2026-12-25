# Review: p3-prepare-demo

**Verdict: PASS**

Reviewed by the same session that wrote the code, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | Alone and without a running app, the script waited 3 minutes in silence | Fixed: only `run.sh` lets it wait; tests added |
| 2 | The message about a foreign document advised to delete it | Reworded: nothing was changed, and which document it is |
| 3 | "5 idle minutes" was wrong for this computer (2 measured) | Texts no longer promise a number |
| 4 | An older test opens the real vector store | Outside this task, `p2-test-store` in the backlog |

Rules checked: only `127.0.0.1` (1), both backends (3), no change to answers or safety layers (4, 5), no network or real model in tests (10), no new dependencies (11), docs in the same diff (16), lessons in `docs/lessons.md` (17).
