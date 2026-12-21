# Scratchpad & Notes

## Observations

- Baseline focused evaluation tests passed 66 tests before changes.
- Ranking metrics used binary relevance and first-occurrence-only gain for duplicate keys.
- Refusal matching normalizes case and curly/straight apostrophes.
- Retry wrapping applies to every judge backend through `create_judge()`.
- Gemini uses `code`; Anthropic uses `status_code` for 429 detection.

## Test-First Results

- Ranking tests initially failed because `ndcg_at_k` and `hit_rate_at_k` were missing.
- Refusal tests initially failed because `src.eval.refusal_metrics` did not exist.
- Retry tests initially failed because `src.eval.judge_retry` did not exist.
- Gemini/Anthropic 429 tests initially failed because only plain `JudgeBackendError` was raised.
- First repository-wide check found format/import issues in newly added tests; scoped formatting and lint fixes resolved them.

## Blockers / Questions

- None.

## References

- `src/eval/retrieval_metrics.py`
- `src/eval/refusal_metrics.py`
- `src/eval/judge_retry.py`
- `config/model_config.yaml`
- `python scripts/check.py`
