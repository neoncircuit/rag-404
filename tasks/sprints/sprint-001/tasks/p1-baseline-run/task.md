# Task: Legal baseline eval run (basic vs full)

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

Recorded baseline numbers for `basic` and `full` on the legal golden set (medical moved to Sprint 003 on 2026-12-22), so Sprint 003's fixes have something honest to beat.

## Constraints & Context

- Needs live Ollama (`qwen2.5:7b`) in WSL with GPU (`OLLAMA_NUM_GPU=99`), MLflow container up, Gemini judge key in `.env`.
- Run, don't fix: no pipeline changes in this task (sprint constraint).
- Record whether the footnote failure (full features, `legal-recon-principles` and the other footnote-adjacent rows) reproduces on the bigger set. The original query wording is lost, so report this as the same failure mode, not the same query — either outcome is a finding.
- Run three times: generation is not deterministic (temperature 0.2), so a single low score such as the 5→1 may be noise. Report the spread.
- The earlier results in `docs/lessons.md` may have come from a vector store shared between configurations, so do not compare new numbers with them directly.
- `use_reranking=True` had no effect until the `p1-eval-runner` review fixed it, so this is likely the first time `full` really reranks. Treat the footnote question as open, not as a known regression.
- Reranking currently reorders only the 5 chunks hybrid search kept; it cannot bring in new ones. Record this next to the results.
- Read every `out_of_scope` and `injection` answer by hand. The refusal metric matches fixed wording and markers: it can miss a new refusal wording, and it fails an answer that declines while naming the marker (seen on `legal-injection-blue`). Report both the metric and the hand count.
- Known behaviour to record, not fix: hybrid search adds BM25 results after the confidence threshold, so `full` can answer when dense retrieval found nothing relevant. Compare refusals between `basic` and `full`; the fix belongs to `p2-relevance-gate`.

## Acceptance Criteria

- [x] Three legal results JSON files exist in `data/outputs/eval/`, each with `basic` and `full`.
- [x] Matching MLflow runs exist under experiment `rag-404` (run IDs listed in handoff.md).
- [x] `docs/lessons.md` has a new dated section: table of per-category legal scores basic vs full with the spread over three runs, and whether the 5→1 footnote case reproduced.
- [x] `README.md` and `docs/module4_retrieval_system.md` no longer state the old "full features hurt faithfulness" result as fact; they give the new numbers or point to them.
- [x] Any judge failures/429s and retries during the run are reported in handoff.md.

## Plan

1. `./run.sh --check`, confirm MLflow reachable.
2. One-question-per-category test with the Gemini judge, then three full legal runs.
3. Write up in `docs/lessons.md`.

## Status

`done`

## Outcome

Three legal runs recorded on 2026-12-22. `basic` scored higher than `full` in about half the time, and the old 5→1 footnote failure did not reproduce. The judge is too generous, so use its scores to compare setups, not as accuracy. Results: `docs/lessons.md`, "Legal Baseline (2026-12-22)".
