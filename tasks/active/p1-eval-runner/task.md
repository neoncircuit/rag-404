# Task: Unified eval runner with MLflow + JSON results

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

One command runs any domain × config combination against the golden sets, logs to MLflow, and writes a results JSON that the deck and later sprints read from.

## Constraints & Context

- `scripts/eval_legal.py` and `scripts/eval_medical.py` are near-duplicates (same `_run_configuration`, `_print_*`, `_filter_configs`, `_parse_args`).
- Configs map to `RAGPipeline.query()` overrides (`use_hybrid`, `use_reranking`, `use_hyde`) plus chunking strategy; `basic` = dense only, `full` = hybrid + rerank + HyDE + recursive chunking.
- MLflow via existing `src/utils/mlflow_client.py` (degrades gracefully if the server is down).
- Depends on `p1-golden-sets` (schema) and `p1-eval-metrics`.

## Acceptance Criteria

- [ ] `scripts/run_eval.py --domain {legal,medical} --configs basic,full [--limit N]` runs end to end.
- [ ] Reads `data/eval/<domain>_golden.jsonl`; reports per-question and per-category aggregates (judge scores, retrieval metrics, refusal correctness, latency).
- [ ] Questions with an empty `relevant` list (e.g. `out_of_scope`) are left out of retrieval averages instead of counting as 0.
- [ ] Writes `data/outputs/eval/<YYYYMMDD-HHMM>_<domain>.json` and logs params/metrics per config to MLflow.
- [ ] Old `eval_legal.py` / `eval_medical.py` either removed with docs updated, or reduced to thin wrappers — no duplicated logic remains.
- [ ] Unit test runs the runner with a fake pipeline + fake judge on a 2-row golden file and checks the JSON shape.
- [ ] `docs/evaluation.md` has a labelled command block per run mode and a mermaid flow of the runner.
- [ ] `python scripts/check.py` exits 0.

## Plan

1. Extract shared logic into the runner; keep CLI small.
2. Results JSON schema first (the deck reads it), then MLflow logging.
3. Tests, then docs.

## Status

`todo`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
