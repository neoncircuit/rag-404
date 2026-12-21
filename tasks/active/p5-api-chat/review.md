# Review

**Verdict: PASS** after the fixes below, made by the reviewer at James's request ("review and fix"). `handoff.md` describes the version before these fixes, so its test names and counts are out of date.

## Findings (fixed)

1. A missing layer 4 result was sent as `passed: true` (rule 6). It is now false, with a warning.
2. The API switched MLflow tracking off. Nothing asked for that, and the handoff did not mention it.
3. The page would have been refused when opened at `localhost`, and `dev_origin` replaced the app's own origin. The `Host` port was not checked.
4. `/api/status` guessed whether Ollama was reachable, never read the GPU, and could fail or block the server.
5. Errors during an answer were not logged. The reply to an unexpected error had no Content-Security-Policy.
6. The lock was released after `done`, so a quick next question could get `busy`.
7. The models were not loaded at start, so the first question had to wait.
8. An empty earlier answer in `history` made the next question fail with 422.
9. Tests that could not fail: the disconnect test ended in `assert True`, and the busy test accepted 200 or 409. Limits, own origin, POST checks and `create_client()` were not really tested. All API tests were rewritten.

## Verified

- Real run with Ollama and the 1994 court judgment in a temporary database: sources with pages, a follow-up question, a refusal, 409 during an answer, and 403 for a foreign host and origin.
- Disconnect mid-answer: server free after 0.13 s, GPU from 94% to 0%, next question answered.
- Models ready 12.5 s after start. The only connections seen at the end of the two checked runs were to Ollama on this computer.
- Six deliberate breaks, each made at least one test fail.
- `python scripts/check.py`: exit 0.

## Residual risk

- `llama_cpp` was tested with fakes only.
- If the browser leaves before the first word, the server stays busy until the model produces it.
- The model did not name the plaintiff from the judgment. That is answer quality, not the API (Sprint 003).
