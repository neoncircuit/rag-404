# Sprint `sprint-001` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-02 | p0-repo-hygiene | Ignore rules fixed, stale docs corrected, 3 months of work committed in 11 groups and pushed | `python scripts/check.py` exit 0 (406 passed); commit coverage 130/130; reviewer PASS |
| 2026-12-21 | p1-ci-repair | CI triggers on `master`, ruff pinned to 0.17.8, five shell scripts executable | `python scripts/check.py` exit 0 (406 passed); reviewer PASS; GitHub CI not yet run at review |
| 2026-12-21 | p1-eval-metrics | NDCG@k, hit rate@k, refusal metric, judge retry on 429s | `python scripts/check.py` exit 0 (449 passed); reviewer PASS after fixes |
| 2026-12-22 | p1-eval-runner | `scripts/run_eval.py` replaces both domain scripts; isolated stores, page-level metrics, results JSON + MLflow; reranker override fixed | `python scripts/check.py` exit 0 (486 passed); real Ollama run; reviewer PASS after fixes; Gemini judge not yet run |
| 2026-12-22 | p1-golden-sets | 19 verified legal questions in four categories, schema and quote tests; medical half moved to Sprint 003 | `tests/test_golden_sets.py` passes with the PDF present; reviewer PASS after fixes; all rows verified by James |
| 2026-12-22 | p1-baseline-run | Three legal runs, `basic` and `full`, recorded in `docs/lessons.md`; old footnote claim corrected | Six finished MLflow runs and three results JSON files; `python scripts/check.py` exit 0; accepted by James, no independent review |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- Medical half of `p1-golden-sets` and its baseline — the CDC PDFs could not be downloaded; moved to Sprint 003 as `p2-medical-golden`
