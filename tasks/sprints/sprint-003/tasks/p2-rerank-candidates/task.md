# Task: Give the re-ranker more results to choose from

**Sprint:** `sprint-003`
**Created:** 2026-12-25

## Goal

With re-ranking on, the search fetches `reranker.max_candidates` (20) chunks and the re-ranker picks the best `n_results` (5). Today both numbers are 5: the re-ranker gets the final chunks and only changes their order, so `max_candidates` has no effect and a missing page stays missing.

## Constraints & Context

- Replaces `p2-rerank-fusion` as the next step, at James' decision on 2026-12-25. A trial on search results showed that combining the two orders does not help while there are only 5 candidates, and adds little with 20.
- Trial with 20 candidates, `full`, four runs: `legal-recon-summary` right in 4 of 4 (before: 0 of 4).
- `query()` and `query_stream()` stay the same (rule 5). `pipeline.py` has at most 732 lines (rule 13).
- Re-ranking stays off by default (rule 4). Without it, nothing changes.
- Refusals for weak evidence must not get worse (rule 6).
- `full` in the evaluation changes, so results files must show the number of candidates.
- No cloud judge without James' word.

## Acceptance Criteria

- [x] With re-ranking on, vector search and keyword search are asked for `max_candidates` chunks, and the answer uses `n_results`; the same on both question paths
- [x] With re-ranking off, both searches are asked for `n_results`, as before
- [x] If the re-ranker model cannot load, the answer still uses at most `n_results` chunks
- [x] If `n_results` is larger than `max_candidates`, no chunk is lost
- [x] Evaluation results record the number of candidates, and the results page shows it; old files still work
- [x] Real run of all legal questions: `legal-recon-summary` tells this case and not *Ochoa* in three of three `full` runs; out-of-scope questions are refused as often as before; recall for analytical questions is not below the committed baseline (0.50)
- [x] The extra time per answer is measured
- [x] `make check` and `pnpm e2e` pass

## Plan

1. Failing tests for the re-ranker and both question paths.
2. `CrossEncoderReranker.candidate_count()`, used by both paths.
3. Evaluation settings, results page, docs.
4. Three evaluation runs with the local judge, for retrieval, refusals and time. Read the analytical answers.

## Status

`done`

## Outcome

The re-ranker chooses from 20 chunks. In three runs, `full` told the right case in every summary, credited the *Caparo* test correctly, and found the pages for analytical questions about as often as `basic` (recall 0.65 and 0.68, before 0.50). Re-ranking stays off by default.
