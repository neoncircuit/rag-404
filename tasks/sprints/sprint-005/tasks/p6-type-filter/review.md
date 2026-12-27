# Review: Limit a question to chosen document types

**Verdict:** PASS

Written by the same session that built it, so it is no independent opinion.

- Every criterion has a test or a trial. The search tests use the real store in all 8 combinations of the switches.
- Checked in addition: a corrected type counts from the next question in the keyword search too (test added).
- A question under a filter can still get text that says "nothing on it" instead of a refusal, because vector search finds passages above the threshold for most questions. That is how the threshold works without a filter as well.
- Residual risk: the mix of two judgments described in `notes.md`. It is not caused by the filter, and the filter does not solve it.
