# Review: p5-collection-guard

**Verdict:** PASS

Reviewed in the same session that wrote the code, so this is not an independent review.

## Checked

- The check runs under the job lock in all four endpoints, and a refusal frees the lock (tested by a second request).
- The reply and the log do not repeat the collection name.
- A quick question after the page itself opens a collection is accepted (existing unit test and the real trial).
- The warm-up thread ends with the server and repeats only when Ollama does not answer.

## Findings, fixed in this diff

1. `api/services.py` had grown past 200 lines; the waiting moved to `api/warm_up.py`.

## Residual risk

- Without the header the API does not check. The page leaves it out only before its first status reply; scripts may do so always.
- The list of documents of a second tab stays old until its next request. Acting on it is refused.
- "Not run" in `handoff.md`.
