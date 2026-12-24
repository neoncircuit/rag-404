# Review: p2-document-injection

**Verdict: PASS**

Reviewed by the same session that wrote the code, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | First rules removed ten normal sentences, one about dosage | Fixed, tests added |
| 2 | `sandwich_instructions: true` had no effect | Works now; set to `false` to keep today's behaviour |
| 3 | The reminder alone does not help in the real run | Stated in `architecture.md`, stays off |
| 4 | Half of the unseen attack sentences are not recognised | Accepted, limits stated in `architecture.md` |

Rules checked: default off with tests for both states (4), same result on both question paths and the summary (5), no hand-typed scores in `docs/` (7), no network in tests (10), `pipeline.py` 724 of 732 lines (13), docs in the same diff (16), lesson in `docs/lessons.md` (17).
