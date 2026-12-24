# Review: p2-rerank-candidates

**Verdict: PASS**

Reviewed by the same session that wrote the code, so this is not an independent review.

| # | Finding | Result |
|---|---|---|
| 1 | Without a re-ranker model, all 20 chunks would have been passed on | Fixed, test added |
| 2 | Old and new `full` runs could not be told apart in results files | `rerank_candidates` is recorded |
| 3 | `legal-recon-principles` is still wrong | Known, was wrong before |

Rules checked: re-ranking off by default, tests for both states (4); same on both question paths (5); all out-of-scope questions refused (6); numbers in `docs/` come from logged runs (7); `pipeline.py` within its limit (13).
