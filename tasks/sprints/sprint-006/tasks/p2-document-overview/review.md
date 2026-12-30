# Review

Same session as the code, so not an independent review.

| Finding | Severity | Status |
|---|---|---|
| Overview stated that a judge found no intent, for a person who was convicted on both charges | high | fixed: outcome only as a checked quote, tests for it |
| Page showed only the first 500 characters of the overview | medium | fixed: whole text |
| Quote for the Constance Chee case is useless (thanks to counsel) | low | open, documented |
| Other lines are not checked (one wrong statement about who lived together) | medium | open, documented; the page says that it is no quote |
| Vague questions about the document itself find no passage and are refused | medium | open, question for James |

Rules: 3 (only `LocalLLMBase`), 4 (off, both states tested), 5 (same step on both paths, test compares the prompts), 6 (test: no passage, no model call), 7 (MLflow runs in `docs/evaluation.md`), 10, 11, 13 checked. `make check` exit 0, 27 of 27 browser tests.

Switched on by James on 2026-12-31. 26 older tests failed then, all because of their fake models or counted calls. They run without the overview now; the test that no prompt names an uploaded file runs both ways. `make check` exit 0 again (1383 Python and 326 page tests).

**Verdict:** PASS
