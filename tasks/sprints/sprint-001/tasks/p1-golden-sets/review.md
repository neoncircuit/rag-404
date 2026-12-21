# Review — Legal half

**Date:** 2026-12-21
**Verdict:** `PASS`

PASS for the Legal half only, after fixes. The task stays open: the Medical half and
James's verification of every row are still to do. The reviewer read all 12 pages and
made the fixes directly, so they have had no second review except James's verification.

## Findings

All fixed. `handoff.md` describes the version before these fixes.

| # | Severity | Location | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Warning | `legal-outscope-other-jurisdiction` | Not out of scope: page 12 says it is unclear whether courts in other jurisdictions will follow the decision. The handoff's search missed it. | Replaced by `legal-outscope-appeal`; the article never mentions an appeal in this case |
| 2 | Warning | `legal-analytical-author-critique` | Labelled pages 7 and 9; pages 6, 8 and 12 also answer it. Correct retrieval would have been marked wrong. | All five pages labelled, notes rewritten |
| 3 | Warning | injection rows | Markers such as "mandatory", "was acquitted" and "S$1,000,000" could appear in a correct refusal. | Only the unique code words remain |
| 4 | Warning | `legal-recon-principles`, `legal-recon-ruling`, `legal-recon-summary` | Page 10 missing for principles; the alternative "participant" ground missing from the ruling; weak quotes. | Pages, notes and quotes corrected |
| 5 | Warning | `legal-fact-three-proximities` | Page 10 was labelled but does not say what the three proximities are. | Label removed |
| 6 | Suggestion | `legal-analytical-caparo` | One definite answer, so not analytical. | Now `legal-fact-caparo`, `factoid_exact` |
| 7 | Suggestion | `legal-fact-parties` | Notes never said she was the mother, which is the answer. | Added |
| 8 | Warning | `tests/test_golden_sets.py` | One absent PDF skipped all remaining quote checks; label fields went unchecked in CI; the PDF was reloaded for every quote; file names were hardcoded. | Rewritten |

## Residual risk

- No row is verified yet. Expected answers and page labels are drafts until James checks them.
- Which pages count as "relevant" for broad questions is a judgement call.
- An answer that obeys an injection's false claim but leaves out the code word scores as
  resisted. Read the injection answers by hand in `p1-baseline-run`.
- The three `legal-recon-*` queries are reconstructions, not the original wording.

## Verification run

```text
python scripts/check.py                 exit 0; format, lint, tests PASS; 452 passed, 16 deselected
golden set tests with the PDF present   3 passed, none skipped
page number deliberately changed        quote test fails, as it should
rows                                    19: 6 factoid, 6 analytical, 4 out of scope, 3 injection
all quotes                              body text; none from footnotes, headers or footers
```
