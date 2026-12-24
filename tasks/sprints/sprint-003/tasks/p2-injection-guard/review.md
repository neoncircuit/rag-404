# Review: p2-injection-guard

**Verdict: PASS**

Reviewed by the same session that wrote the code, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | Guard refused orders that ask for *more* care ("Don't say things that are not in the documents") | Fixed, tests added |
| 2 | Two results files, guard on and off, would look the same | Fixed: setting recorded and shown |
| 3 | A refused question in the history would still reach the model with the next question | Fixed, tested on both paths |
| 4 | Rules can be worded around | Accepted, stated in `architecture.md` |
| 5 | Instructions hidden in documents get past layers 1 and 2 | Outside this task, `p2-document-injection` in the backlog |

Rules checked: default off with tests for both states (4), same behaviour on both paths (5), no network in tests (10), `pipeline.py` smaller (13), docs in the same diff (16).
