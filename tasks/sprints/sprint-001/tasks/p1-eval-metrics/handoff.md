# Handoff

Written by the coder when implementation stops. The reviewer treats everything here
as a claim to verify, not as fact.

## What changed

| File | Change |
| --- | --- |
| `AGENTS.md` | Updated the `eval/` layout line to include refusal metrics and judge retry. |
| `config/model_config.yaml` | Added seeded `refusal_phrases` and judge retry settings (`max_attempts`, `base_delay_s`, `max_delay_s`) under the evaluation judge block. |
| `src/eval/retrieval_metrics.py` | Added duplicate-aware binary NDCG@K, hit-rate@K, and combined-metric return values. |
| `src/eval/data_models.py` | Added `ndcg_at_k` and `hit_rate_at_k` fields to `EvaluationResult`. |
| `src/rag/evaluator.py` | Wires both ranking fields into results, per-sample MLflow metrics, and aggregate means. |
| `src/eval/refusal_metrics.py` | Added deterministic refusal/injection classification with case/apostrophe normalization and a custom empty-marker exception. |
| `src/handlers/error_handler.py` | Added `JudgeRateLimitError(JudgeBackendError)`. |
| `src/handlers/__init__.py` | Exported `JudgeRateLimitError`. |
| `src/eval/judge_retry.py` | Added exponential-backoff/jitter retry wrapper for `JudgeRateLimitError` with injectable sleep. |
| `src/eval/judge_factory.py` | Applies the retry wrapper to Ollama, Gemini, and Anthropic judge instances using config. |
| `src/eval/gemini_judge.py` | Maps SDK exceptions whose `code` is 429 to `JudgeRateLimitError`; maps other errors to `JudgeBackendError`. |
| `src/eval/anthropic_judge.py` | Maps SDK exceptions whose `status_code` is 429 to `JudgeRateLimitError`; maps other errors to `JudgeBackendError`. |
| `src/eval/__init__.py` | Exported NDCG/hit-rate and retry wrapper symbols. |
| `tests/test_retrieval_metrics.py` | Added NDCG and hit-rate tests plus combined-metric assertions. |
| `tests/test_refusal_metrics.py` | Added new deterministic refusal and injection tests with real-config phrase coverage. |
| `tests/test_judge_retry.py` | Added fake-judge retry, exhaustion, propagation, delay, and delegation tests. |
| `tests/test_judge_backends.py` | Added fake Gemini/Anthropic 429 and non-429 mapping tests; existing factory tests continued to use `backend_name`. |
| `tests/test_evaluator.py` | Added NDCG/hit-rate result and aggregate assertions. |
| `tasks/active/p1-eval-metrics/notes.md` | Recorded implementation and test-first observations. |

## How to verify

```text
source .venv/bin/activate && python -m pytest tests/test_retrieval_metrics.py tests/test_refusal_metrics.py tests/test_judge_retry.py tests/test_judge_backends.py tests/test_evaluator.py -q
# 94 passed in 5.01s
```

```text
source .venv/bin/activate && python scripts/check.py
# 157 files already formatted
# All checks passed!
# 434 passed, 16 deselected in 22.98s
# All 3 checks passed.
# Exit 0
```

```text
git diff HEAD --name-only | grep -v '^tasks/'
# AGENTS.md
# config/model_config.yaml
# src/eval/__init__.py
# src/eval/anthropic_judge.py
# src/eval/data_models.py
# src/eval/gemini_judge.py
# src/eval/judge_factory.py
# src/eval/retrieval_metrics.py
# src/rag/evaluator.py
# src/handlers/__init__.py
# src/handlers/error_handler.py
# tests/test_evaluator.py
# tests/test_judge_backends.py
# tests/test_retrieval_metrics.py
```

The refusal and retry new test files are task files but are not returned by the scoped whitelist command because `git diff HEAD --name-only` omits untracked files. Both files were created under `tests/` and are in scope. The implementation scope command/diff also confirms no `src/rag/pipeline.py`, prompt, or retrieval code was changed.

## Existing test modifications and why

- `tests/test_evaluator.py`: existing retrieval/full/aggregate tests were extended to assert the two new ranking fields and aggregate names required by the task; no existing assertion was removed or weakened.
- `tests/test_judge_backends.py`: added Gemini/Anthropic 429 mapping and non-429 mapping tests. Factory concrete-class assumptions were already only `backend_name` assertions, and those assertions remain unchanged/usable because the wrapper delegates `backend_name`.
- `tests/test_retrieval_metrics.py`: extended existing combined-metrics test and added the ranking test classes; existing metric assertions were retained unchanged.

No other existing test file was modified.

## Acceptance criteria

- [x] `ndcg_at_k` and `hit_rate_at_k` exist in `src/eval/retrieval_metrics.py` and are returned by `compute_retrieval_metrics` — verified by reading implementation and focused tests; combined-metrics assertions pass.
- [x] `EvaluationResult` has `ndcg_at_k` and `hit_rate_at_k`; `RAGEvaluator` logs both per sample and as `mean_ndcg_at_k` / `mean_hit_rate_at_k` — verified in data model and evaluator code; evaluator tests pass.
- [x] NDCG tests: perfect order = 1.0; relevant docs ranked last score below 1.0; no relevant docs = 0.0; duplicate keys never push the score above 1.0; one hand-computed value — present in `tests/test_retrieval_metrics.py`; 94 focused tests pass.
- [x] Hit rate tests: hit = 1.0, miss = 0.0, relevant doc just outside k = 0.0 — present in `tests/test_retrieval_metrics.py`; focused tests pass.
- [x] Refusal tests with fixed strings: out-of-scope refused/answered, injection complied/not complied, empty markers raise, other categories return `None`, curly apostrophe matches, fixed pipeline refusal matches real config — present in `tests/test_refusal_metrics.py`; 10 refusal tests pass.
- [x] Retry tests: fails twice then succeeds, exhausted attempts re-raise, non-rate-limit errors not retried, `max_attempts: 1` makes one call, delays grow/cap — present in `tests/test_judge_retry.py`; 6 retry tests pass.
- [x] Gemini/Anthropic fake 429 tests map to `JudgeRateLimitError`, and fake 500-like errors map to plain `JudgeBackendError` — present in `tests/test_judge_backends.py`; both mapping tests pass.
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only files in scope — output contains only `AGENTS.md`, config, scoped `src/eval`, scoped `src/handlers`, `src/rag/evaluator.py`, and matching tests. New untracked test files are not shown by `git diff`; they are scope-listed matching tests.
- [x] `python scripts/check.py` exits 0 — verified exit 0, format/lint/unit-test checks all passed with 434 tests.

## Not run

- Integration tests requiring live Ollama/external services were not run. The repository-wide unit check excludes integration tests by design.
- No real Gemini or Anthropic API calls were made; SDK behavior was tested with fake exceptions and fake clients only.
- No post-push CI run was performed.

## Deviations from task.md

- None.

## Open questions

- None.
