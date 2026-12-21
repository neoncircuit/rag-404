# Sprint `sprint-001` Retrospective

**Dates:** 2026-11-29 → 2026-12-22 (planned to end 2026-12-06)
**Goal:** GitHub shows the real project, and we have a measured baseline (basic vs full features, legal) on a verified golden set.
**Outcome:** `completed`, for the legal half. The original goal also covered medical.

## Results

| Task | Status | Note |
| --- | --- | --- |
| p0-repo-hygiene | done | Three months of work committed and pushed |
| p1-ci-repair | done | CI runs on `master` |
| p1-eval-metrics | done | NDCG, hit rate, refusal metric, judge retry |
| p1-golden-sets | done | 19 legal questions verified by James; medical moved to Sprint 003 |
| p1-eval-runner | done | One runner, isolated stores, JSON and MLflow results |
| p1-baseline-run | done | Basic scored higher than full; old footnote failure did not reproduce |

## What Went Well

- Reviewing before trusting results paid off: the runner review found that `full` had never reranked, which would have made the baseline wrong.
- Running three times and reading the answers by hand showed what the averages hid.

## What Could Be Improved

- The sprint ran 16 days past its planned end.
- The judge key and model were not tested until the last task, when both the route and the model had to change.
- The results files do not store the retrieved text, so one retrieval had to be repeated to explain a failure.

## Lessons Learned

- An LLM judge that sees only the retrieved text rewards "the context does not say" even when the article has the answer → distilled to `docs/lessons.md` (Legal Baseline)
- A single low score is not a finding; the 5→1 did not come back in three runs → distilled to `docs/lessons.md` (Legal Baseline)

## Velocity

- Planned: 5 tasks
- Completed: 6 tasks (5 planned, 1 added)
- Completion: 100% of planned tasks, with the medical half removed from two of them
- Carried over to: Sprint 003 (`p2-medical-golden`)

## Scope Changes

- Added `p1-ci-repair`: CI was not running on `master`.
- Removed the medical golden set and its baseline.
- Launcher fixes, dependency repair and `make dev` were done outside the task list, at James's request.
- Still open: the `.claude/` commands named in `tasks/index.md` (`/commit`, `/finish-task`) were never copied in.
