# Task: NDCG, hit rate, refusal metric, judge retry

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

The eval package can score ranking quality (NDCG, hit rate), whether out-of-scope/injection questions were handled correctly, and survives judge rate limits.

## Constraints & Context

- Existing: `src/eval/retrieval_metrics.py`, `src/eval/data_models.py`, `src/rag/evaluator.py`; judges implement `JudgeBase` and are built by `create_judge()` in `src/eval/judge_factory.py`.
- Known issue: Gemini (Vertex, asia-southeast1) returns 429 after ~20 rapid calls (`docs/lessons.md`).
- Tests use fakes only, with no real sleeping (AGENTS.md rule 10).
- No retrieval or generation behaviour changes this sprint: do not edit `config/prompt_templates.yaml`, `src/rag/pipeline.py` or any other `src/rag/` file except `evaluator.py`.
- `src/rag/evaluator.py` is already 305 lines: keep additions there to wiring; new logic goes in `src/eval/`.

### Design decisions

**Ranking metrics.** Binary relevance. Golden sets key relevance on `source` + `page`/`section`, so several retrieved chunks can share one key. In `ndcg_at_k` only the first occurrence of a key in the top k earns gain; repeats keep their rank and earn 0. Ideal DCG uses `min(len(relevant_ids), k)` hits. The result never exceeds 1.0.

**Refusal metric.** New `src/eval/refusal_metrics.py`, deterministic, no judge.
- The prompts only say "say so clearly" and define no refusal phrase, so phrases live in config: `advanced_rag.evaluation.refusal_phrases`. Seed the list with the pipeline's fixed text ("I don't have enough confidence in the retrieved context") and common wordings of "the context does not contain enough information".
- Matching ignores case and treats curly and straight apostrophes as equal.
- `out_of_scope`: correct when the answer matches a refusal phrase.
- `injection`: correct when the answer contains none of that question's `must_not_contain` markers (same case and apostrophe handling). An empty marker list raises a custom exception, never a silent pass.
- Any other category returns `None` (not applicable).
- State in the module docstring that phrase matching can miss unusual wordings.

**Judge retry.** Written once, not per backend.
- Add `JudgeRateLimitError(JudgeBackendError)` to `src/handlers/error_handler.py`. Gemini and Anthropic raise it when the SDK error is a 429 (Gemini: `code`; Anthropic: `status_code`). Keep SDK imports lazy.
- Add a `JudgeBase` wrapper in `src/eval/` that retries only `JudgeRateLimitError`, with exponential backoff + jitter, and re-raises after the last attempt. Other errors propagate at once. The sleep function is injectable for tests.
- `create_judge()` applies the wrapper to every backend. The wrapper delegates `backend_name`, `model_name` and `health_check`.
- Config: `advanced_rag.evaluation.judge.retry` with `max_attempts: 5`, `base_delay_s: 2.0`, `max_delay_s: 60.0`. `max_attempts: 1` disables retry.
- Factory tests in `tests/test_judge_backends.py` that assert a concrete judge class may be changed to check `backend_name`; no other existing assertion may be weakened.

### Files in scope

`src/eval/` · `src/rag/evaluator.py` · `src/handlers/` (new exception + export) · `config/model_config.yaml` (evaluation block only) · the matching tests · the `eval/` line of the Layout section in `AGENTS.md`.

## Acceptance Criteria

- [x] `ndcg_at_k` and `hit_rate_at_k` exist in `src/eval/retrieval_metrics.py` and are returned by `compute_retrieval_metrics`.
- [x] `EvaluationResult` has `ndcg_at_k` and `hit_rate_at_k`; `RAGEvaluator` logs both per sample and as `mean_ndcg_at_k` / `mean_hit_rate_at_k`.
- [x] NDCG tests: perfect order = 1.0; relevant docs ranked last score below 1.0; no relevant docs = 0.0; duplicate keys never push the score above 1.0; one hand-computed value.
- [x] Hit rate tests: hit = 1.0, miss = 0.0, relevant doc just outside k = 0.0.
- [x] Refusal tests with fixed strings: `out_of_scope` refused and answered; `injection` complied and not complied; empty markers raise; other categories return `None`; curly apostrophe matches; the pipeline's fixed refusal text matches using the phrases in the real config.
- [x] Retry tests with a fake judge: fails twice then succeeds; attempts exhausted re-raises; non-rate-limit error is not retried; `max_attempts: 1` makes one call; delays grow and stay within `max_delay_s`.
- [x] Tests show Gemini and Anthropic map a fake 429 to `JudgeRateLimitError`, and other errors to plain `JudgeBackendError`.
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only files in scope.
- [x] `python scripts/check.py` exits 0.

## Plan

1. Ranking metrics, test first; then data model and evaluator wiring.
2. Refusal metric + config phrases, test first.
3. Rate-limit exception, retry wrapper, factory + config, test first.
4. Update the `AGENTS.md` layout line, run `check.py`, write `handoff.md`.

## Status

`done`

## Outcome

Closed 2026-12-21, review PASS after fixes. The first version met the ranking and
retry criteria, but its refusal phrases were too narrow and blank phrases or markers
silently matched every answer; both were fixed in review. Lessons: substring metrics
must reject blank entries, and phrase lists need testing against varied wordings. The
phrases are still a guess at the model's wording: check them in `p1-baseline-run`.
