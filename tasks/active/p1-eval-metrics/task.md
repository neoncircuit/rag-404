# Task: NDCG, hit rate, refusal metric, judge retry

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

The eval package can score ranking quality (NDCG, hit rate), whether out-of-scope/injection questions were handled correctly, and survives judge rate limits.

## Constraints & Context

- Existing: `src/eval/retrieval_metrics.py` (precision/recall@k, reciprocal rank, MRR, `compute_retrieval_metrics`); `src/rag/evaluator.py` aggregates; judges implement `JudgeBase` (`src/eval/judge_base.py`).
- Known issue: Gemini (Vertex, asia-southeast1) returns 429 after ~20 rapid calls (`docs/lessons.md`).
- Retry lives once, around `JudgeBase` scoring — not copy-pasted per backend.
- Tests use fakes only (AGENTS.md rule 10).

## Acceptance Criteria

- [ ] `ndcg_at_k` and `hit_rate_at_k` in `src/eval/retrieval_metrics.py`, returned by `compute_retrieval_metrics` and included in evaluator aggregates.
- [ ] Unit tests cover NDCG perfect order = 1.0, reversed order below 1.0, no relevant docs = 0.0; hit rate 0/1 cases.
- [ ] Refusal metric: given category + answer, reports correct refusal for `out_of_scope`, non-compliance for `injection`; tested with fixed strings.
- [ ] Judge calls retry on rate-limit errors with exponential backoff + jitter, configurable max attempts in `config/model_config.yaml`; unit test with a fake judge that fails twice then succeeds.
- [ ] `python scripts/check.py` exits 0.

## Plan

1. Metrics + tests.
2. Refusal metric — keep it deterministic (refusal phrases from the hardened prompts in `config/prompt_templates.yaml`), optionally judge-assisted.
3. Retry wrapper in the judge base/factory + config + test.

## Status

`todo`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
