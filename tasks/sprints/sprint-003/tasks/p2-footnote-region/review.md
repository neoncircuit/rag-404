# Review: p2-footnote-region

**Verdict: PASS**, with criterion 8 not met. James decided on 2026-12-25 to keep the feature, off by default. The code has no open findings.

Reviewed by the same session that wrote the code, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | Criterion 8 (real run) not met: the summary question still takes facts from *Ochoa* | Accepted by James. The cause is retrieval for broad questions |
| 2 | Raised footnote numbers were taken for page numbers | Fixed, test added |
| 3 | The new method made `ingestion.py` longer | Moved to `pdf_regions.py` |
| 4 | The quality check would have counted a page with footnotes twice | Fixed, test added |

**Recommendation: keep it, off by default.** It fixes questions about facts in footnotes and shows the user which sources are footnotes. The summary question needs better retrieval, which is a task of its own.

Rules checked: default off with tests for both states (4), same prompt text on both question paths and the summary (5), no hand-typed scores in `docs/` (7), no network in tests (10), `pipeline.py` unchanged (13), docs in the same diff (16).
