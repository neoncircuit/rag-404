# Review

**Date:** 2026-12-21
**Verdict:** `PASS`

PASS after fixes. The reviewer made the fixes below directly, under the human's
workflow of 2026-12-21 (review and fix in the planning session), so they have not
had a second, independent review.

## Findings

All fixed. New tests covered 1, 2 and 4 and failed before the fix.

| # | Severity | Location | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Warning | `config/model_config.yaml` | Refusal phrases missed common wordings, e.g. "the provided context does not contain…" and the prompts' own "the documents do not contain…". Correct refusals would score as failures. (Refusal criterion) | Shorter substrings; tests for six wordings and one normal answer |
| 2 | Warning | `src/eval/refusal_metrics.py` | A blank phrase or marker matched every answer, and an empty phrase list scored every refusal wrong, all silently. (Refusal criterion) | Empty or blank lists raise `EvaluationError` |
| 3 | Warning | `src/eval/refusal_metrics.py`, `src/eval/judge_retry.py` | An exception defined outside `error_handler.py`, and a bare `RuntimeError`. (AGENTS.md code conventions) | Reuse `EvaluationError`; loop restructured so the unreachable raise is gone |
| 4 | Warning | `src/eval/judge_retry.py` | Retries were not logged, but `p1-baseline-run` must report them. | Warning logged per retry |
| 5 | Suggestion | `tests/test_judge_retry.py` | Nothing tested that `create_judge()` applies the retry config. (Retry criterion) | Factory test added |
| 6 | Suggestion | `src/eval/judge_retry.py` | Docstrings did not follow the project format. (Hard rule 9) | Rewritten |

## Residual risk

- Refusal phrases are a guess at the model's wording. Check them against real answers
  in `p1-baseline-run` before trusting the refusal score.
- Phrases are matched anywhere in the answer, so an answer that says "cannot answer" and
  then answers anyway counts as a refusal.
- No real Gemini or Anthropic call was made. The installed SDKs' 429 errors were
  constructed locally and carry the attributes the code checks.
- Integration tests were not run.

## Verification run

```text
python scripts/check.py                 exit 0; format, lint, tests PASS; 449 passed, 16 deselected
new review tests before the fixes       13 failed
git diff HEAD --name-only + untracked   only files in scope
```
