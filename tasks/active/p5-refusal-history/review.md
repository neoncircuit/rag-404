# Review

**Verdict: PASS.** Planned, written and checked in one session at James's request, so no second person or tool has reviewed it.

## What changed

`without_refusals()` in `src/rag/refusal.py` drops refused turns. `query()` and `query_stream()` call it first, so the search question and the answer prompt are both free of them. Neither app needed a change. `pipeline.py` still has 777 lines.

## Verified

- 11 new tests; 9 of them failed without the fix, on both paths. `python scripts/check.py` and `pnpm e2e` exit 0.
- Real model (qwen2.5:7b, the 1994 judgment, separate database), the same chats before and after:

| Chat | Before | After |
|---|---|---|
| Refusal in the middle | both later questions refused | both answered |
| Two refusals in a row | later questions answered | answered |
| Refusal first | later questions answered | answered |
| No refusal, new topics | answered | answered |

  The first, second and fourth were also run with the history as Streamlit sends it, with the same result. Follow-ups such as "Why did it decide that?" are still rewritten.

So a refusal did not always block the chat, as `p5-web-serve` suggested: it did in one of three chats that contained one.

## Residual risk

- The fix was measured with one model and one document.
- A follow-up to a refused question ("and in Celsius?") no longer knows what it refers to.
- Streamlit's screen itself was not opened; only its history format was tested.

## Found, not changed

Streamlit sends the current question as part of the history, so the model sees it twice. `docs/web_api.md` allows earlier messages only. It caused no wrong result here, and Streamlit is retired in `p5-retire-streamlit`.
