# Handoff

Written by the coder when implementation stops. The reviewer treats everything here
as a claim to verify, not as fact.

## What changed

| File | Change |
| --- | --- |
| `src/eval/golden_set.py` | Added JSONL loading, field/category validation, unique-ID checks, and first-N-per-category limiting. |
| `src/eval/reporter.py` | Added overall/by-category valid-score aggregation with n and mean fields. |
| `src/eval/runner.py` | Added top-level domain/config orchestration, preflight, source/PDF checks, page-key metrics, JSON assembly, and git/golden metadata. |
| `src/eval/run_config.py` | Added per-config temporary store/pipeline execution, source ingestion, question isolation, and config JSON blocks. |
| `src/eval/execution.py` | Added real judge preflight, per-criterion judge handling, and atomic JSON snapshots. |
| `src/eval/__init__.py` | Exported loader, limiter, aggregator, and runner-facing evaluation symbols. |
| `src/rag/evaluator.py` | Added optional injected `judge` and public `score_criterion`; generation scoring continues independently after criterion failures. |
| `src/utils/mlflow_client.py` | Added public `run_id` for recording active run IDs or null. |
| `scripts/run_eval.py` | Added argument parsing and `--help`; deleted-domain runners are no longer used. |
| `scripts/eval_legal.py` | Deleted, as listed by task scope. |
| `scripts/eval_medical.py` | Deleted, as listed by task scope. |
| `tests/test_eval_runner.py` | Added fake-only runner/loading/aggregation/isolation/preflight tests. |
| `tests/test_eval_legal.py` | Deleted with the removed legacy script. |
| `docs/evaluation.md` | Replaced legacy runner commands with unified runner modes, flow, JSON fields, and status. |
| `docs/testing_with_real_documents.md` | Replaced removed legal/medical scripts with unified legal/medical commands. |
| `docs/module4_retrieval_system.md` | Updated the evaluation command reference. |
| `docs/fine_tuning_guide.md` | Replaced removed script references. |
| `docs/interview_prep.md` | Replaced removed script references. |
| `AGENTS.md` | Updated the domain evaluation command to `scripts/run_eval.py`. |
| `tasks/active/p1-eval-runner/notes.md` | Recorded implementation and verification observations. |

## How to verify

```text
source .venv/bin/activate && python scripts/run_eval.py --help
# exit 0; help printed without loading a model
```

```text
git grep -nE 'eval_legal|eval_medical' -- src scripts tests docs AGENTS.md
# no output
```

```text
source .venv/bin/activate && python -m pytest tests/test_eval_runner.py -q
# 10 passed in 2.11s
```

```text
source .venv/bin/activate && python -m pytest tests/test_eval_runner.py tests/test_evaluator.py tests/test_golden_sets.py -q
# 27 passed in 2.70s
```

```text
source .venv/bin/activate && python scripts/check.py
# 166 files already formatted
# All checks passed!
# 462 passed, 14 deselected in 26.85s
# All 3 checks passed; exit 0
```

```text
source .venv/bin/activate && python scripts/run_eval.py --domain medical --configs basic,full >/dev/null 2>&1
# exit 1; missing data/eval/medical_golden.jsonl before model loading
```

```text
find data/embeddings -type f -print0 2>/dev/null | sort -z | xargs -0 sha256sum 2>/dev/null | sha256sum
# before: 1c6c0f9ff0ff7c3c6380fb40cdf9aea9b36833ca6bf8e841cf37b5878a127f3f
# after:  1c6c0f9ff0ff7c3c6380fb40cdf9aea9b36833ca6bf8e841cf37b5878a127f3f
```

## Acceptance criteria

- [x] `scripts/run_eval.py --domain {legal,medical} --configs basic,full [--limit N]` exists; `--help` exits 0 without loading a model — verified by `python scripts/run_eval.py --help`, exit 0.
- [x] `git grep -nE "eval_legal|eval_medical" -- src scripts tests docs AGENTS.md` returns nothing — verified; no output.
- [x] Unit test runs basic and full with fake pipeline/judge on all four categories and checks JSON fields — `tests/test_eval_runner.py::test_runs_basic_full_and_writes_json` passed and checked top/config/question fields.
- [x] Unit tests cover isolated temporary stores, repeated page keys, empty relevance, null 0/judge exceptions, blocked injection, question isolation, and down MLflow — all in `tests/test_eval_runner.py`; 10 runner tests passed.
- [x] Unit tests cover missing golden/PDF, unverified rows, and failed judge preflight exit-1 cases — `test_runner_exit_missing_golden`, `test_exit_missing_pdf_and_unverified`, and `test_failed_preflight` passed.
- [x] Local smoke run with real Ollama and Ollama judge exits 0 — command, duration, and JSON path are recorded under Smoke run below.
- [x] `data/embeddings/` unchanged by smoke run — before/after aggregate hash both match `1c6c0f9...`.
- [x] `docs/evaluation.md` has labelled local/cloud/limit command blocks, a Mermaid runner flow, and JSON fields — verified by reading the Running an Evaluation and Golden Set sections.
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only files in scope — observed changes are only AGENTS, scoped docs, evaluator/MLflow/eval modules, scripts/deleted scripts, and matching tests; untracked new scope files are listed by `git status --short` and are not included in `git diff`, as expected.
- [x] `python scripts/check.py` exits 0 — 462 passed, 14 deselected, format/lint/unit all passed.

## Smoke run

Command:

```bash
/usr/bin/time -f 'duration=%e seconds exit=%x' source .venv/bin/activate && python scripts/run_eval.py --domain legal --configs basic,full --limit 1
```

The shell-compatible actual command was run with an activated virtualenv:

```bash
python scripts/run_eval.py --domain legal --configs basic,full --limit 1
```

- Judge: Ollama (`qwen2.5:7b`)
- Duration: 91.25 seconds
- Exit: 0
- JSON path: `data/outputs/eval/20261221-1442_legal.json`
- Basic chunks: 118
- Full chunks: 77
- MLflow runs: `eval-legal-basic` and `eval-legal-full`
- Scores are smoke-run only and are not reported as performance results.

## Not run

- Cloud judges (Gemini/Anthropic) were not used in the smoke run or live verification.
- The medical domain was not run beyond the missing-file exit check because `data/eval/medical_golden.jsonl` does not exist yet.
- Integration tests were not separately run; `python scripts/check.py` ran the repository unit suite as configured.

## Deviations from task.md

- None.

## Open questions

- None.
