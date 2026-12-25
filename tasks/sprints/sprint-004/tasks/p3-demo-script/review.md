# Review: p3-demo-script

**Verdict: PASS**

Reviewed by the same session that wrote it, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | The draft wanted to say that the model falls for the short S$1,000,000 order without the guard. One try showed that it can decline | Script now names the longer order from the evaluation |
| 2 | "Refuses before the model is even asked" was not exact, because the model may rewrite the question first | Reworded |
| 3 | Uploaded documents carry their temporary path into the prompt, and answers sometimes repeat it. This goes against `docs/web_api.md` | Outside this sprint's limits (no change to how answers are written). `p2-source-name`; the script uses the order in which it did not appear in 10 chats, and lists it as a known limit |

Rules checked: runs offline (1), guard stays off by default with tests for on and off (4), scores name their run (7), no new dependencies (11), docs in the same diff (16).
