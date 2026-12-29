# Review

**Verdict: PASS.** Code and review come from the same session, so nobody else has checked it.

| Criterion | Checked |
|---|---|
| Both backends, streamed and whole | `test_llm_usage.py`; Ollama also for real, llama.cpp only with fakes |
| All calls added up | `test_answer_usage.py`; seen for real with a follow-up question and `full` |
| Cut prompt reported as full | Test, and for real at question 11 of a chat |
| Both answer paths equal | `test_answer_usage.py`, also for refusals |
| `usage` in `done`, null without a model | Tests; saved replies compared with the real API code |
| Page | 268 unit and 24 browser tests; looked at in Night shift dark, Case file light, and 390 pixels wide |
| Checks | `make check` exit 0 (1314 Python, 268 page tests), build and browser tests pass |

## Found and fixed

1. A shortened prompt would have shown as half full. It now shows as full with a warning.
2. A missing or broken count would have lost the whole answer on the page. It is now ignored.

## Residual risk

- The check for a cut prompt is an estimate. Text with few bytes per token can pass unnoticed.
- Before this task long chats were cut as well, only nobody could see it. That is not fixed here.
