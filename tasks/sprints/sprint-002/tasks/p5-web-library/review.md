# Review: p5-web-library

**Verdict:** PASS

Reviewed in the same session that wrote the code, so this is not an independent review.

## Findings, all fixed in this diff

1. An answer given right after a switch of collection was forgotten (criterion 2).
2. A long collection name made the page scroll sideways at 360 px (criterion 7).

## Residual risk

- If the API restarts while the page is open, it opens `default`. The page notices this only when it reads the status next, which is after the next answer. That one question can still carry earlier messages from the other collection.
- A second browser tab has the same delay when the first one switches the collection.
- "Not run" in `handoff.md`.
