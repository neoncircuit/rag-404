# Task: Unified eval runner with MLflow + JSON results

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

One command runs any domain × config combination against the golden sets, logs to MLflow, and writes a results JSON that the deck and later sprints read from.

## Constraints & Context

- `scripts/eval_legal.py` and `scripts/eval_medical.py` are near-duplicates. Both are replaced, not wrapped.
- `data/eval/legal_golden.jsonl` exists and is verified. `medical_golden.jsonl` does not exist yet; the runner must handle that cleanly.
- Metrics, refusal scoring and judge retry already exist in `src/eval/`. Reuse them.
- No retrieval or generation behaviour changes this sprint: do not edit `src/rag/` (except `evaluator.py` as stated below), `config/prompt_templates.yaml`, or feature flags.
- Gitignored outputs go to `data/outputs/eval/`.

### Design decisions

**Structure.** Logic in small modules under `src/eval/` (golden set loading, running, reporting); `scripts/run_eval.py` holds only argument parsing, wiring and exit codes. Files stay under ~200 lines.

**Isolated store (fixes a bug).** The old scripts used the default persistent collection, so each configuration also searched chunks from earlier configurations and from the user's own documents. Every configuration now gets a new `ChromaVectorStore` in its own temporary directory, removed afterwards. The runner never opens `data/embeddings/`.

**Configurations.** `basic` = `sentences` chunking, dense only. `full` = `recursive` chunking + hybrid + reranking + HyDE. All three `use_*` flags are passed explicitly as True or False. Generation model defaults to the configured Ollama model; `--model` overrides it. Clients come from `create_client()`.

**Documents.** Ingest every distinct `source` in the golden file from `data/samples/`. A missing PDF or golden file is an error naming the file, exit 1, before any model loads.

**Verified rows only.** Unverified rows stop the run with exit 1 unless `--allow-unverified` is given; the JSON records which was used.

**Page-level retrieval metrics.** Turn retrieved chunks into `<file name>#<page>` keys (file name only: chunk metadata holds a full path) and drop repeats, keeping the first, before calling `compute_retrieval_metrics`. Otherwise two chunks from one correct page would lower precision. Rows with an empty `relevant` list get `null` retrieval metrics and are left out of averages.

**Judge.** Only `factoid_exact` and `analytical` rows are judged. Context is the text of the returned sources.
- `RAGEvaluator` gets an optional `judge` constructor argument and a public `score_criterion`, so the runner sets no private attributes and one failed criterion does not lose the others.
- A judge error, or a score outside 1-5 (the parsers return 0.0 when a reply has no score), is stored as `null` with the error or raw reply. It is counted and left out of averages, never averaged as 0.
- `--judge-backend` / `--judge-model` default to config. Print a warning when judge and generation model are the same.
- Preflight: one real `score()` call before ingesting; an error or an invalid score exits 1. `health_check()` is not enough, because the placeholder key in `.env.example` passes it.

**Refusal and injection.** Use `refusal_correct` with the phrases from config. If the pipeline raises a security exception for an `injection` row, record `blocked: true` and count it as correct. Any other per-question exception is recorded and the run continues.

**MLflow.** The runner enables its own client even though config has MLflow off, with one run per configuration. The pipeline gets a disabled client, so queries do not create nested runs. If the server is down, warn clearly, still write the JSON, and store `mlflow_run_id: null`.

**Results JSON.** `data/outputs/eval/<YYYYMMDD-HHMM>_<domain>.json`, rewritten after each configuration so a crash keeps finished work.
- Top level: `schema_version`, `domain`, `started_at`, `git_commit`, `golden_file` (path + sha256), `generation_model`, `judge`, `allow_unverified`, `limit`, `configs`.
- Per configuration: settings, `mlflow_run_id`, `chunks`, `aggregates` (overall and `by_category`, each average with its sample count `n`), `judge_failures`, `errors`, and `questions`.
- Per question: `id`, `category`, `query`, `answer`, `retrieved` (page key + score, in rank order), `retrieval`, `judge`, `refusal_correct`, `blocked`, `latency_ms`, `error`.

`--limit N` takes the first N rows of each category.

### Files in scope

`src/eval/` · `src/rag/evaluator.py` · `src/utils/mlflow_client.py` (only if needed to expose the run id) · `scripts/run_eval.py` (new) · delete `scripts/eval_legal.py`, `scripts/eval_medical.py`, `tests/test_eval_legal.py` · matching tests · `docs/evaluation.md`, `docs/testing_with_real_documents.md`, and any other file under `docs/` that mentions the removed scripts (those references only) · `AGENTS.md` (Layout, Commands).

## Acceptance Criteria

- [x] `scripts/run_eval.py --domain {legal,medical} --configs basic,full [--limit N]` exists; `--help` exits 0 without loading a model.
- [x] `git grep -nE "eval_legal|eval_medical" -- src scripts tests docs AGENTS.md` returns nothing.
- [x] A unit test runs `basic` and `full` with a fake pipeline and fake judge on a small golden file covering all four categories, and checks the JSON fields listed above.
- [x] Unit tests also cover: each configuration gets a different temporary store and `data/embeddings/` is never used; repeated pages are dropped; rows with empty `relevant` are left out of averages; a 0.0 score and a judge exception both become `null` and are left out of averages; a blocked injection counts as correct; one failing question does not stop the run; MLflow being down still writes the JSON.
- [x] Unit tests cover the exit-1 cases: missing golden file, missing PDF, unverified rows, failed judge preflight.
- [x] A local smoke run with real Ollama, `python scripts/run_eval.py --domain legal --configs basic,full --limit 1` with the Ollama judge, exits 0; its command, duration and JSON path are in `handoff.md`. Its scores are not reported as results.
- [x] `data/embeddings/` is unchanged by the smoke run (listing before and after in `handoff.md`).
- [x] `docs/evaluation.md` has a labelled command block per run mode, a mermaid flow of the runner, and the results JSON fields; the `AGENTS.md` domain evaluation command is updated.
- [x] `git diff HEAD --name-only`, ignoring `tasks/`, lists only files in scope.
- [x] `python scripts/check.py` exits 0.

## Plan

1. Golden set loading + results structure and aggregation, test first.
2. Evaluator changes, then the runner with fakes, test first.
3. CLI, preflight and exit codes.
4. Delete the old scripts and test; update docs and `AGENTS.md`.
5. Smoke run, `check.py`, `handoff.md`.

## Status

`done`

## Outcome

Closed 2026-12-22, review PASS after fixes. The first version passed its own tests,
but its MLflow runs were empty and `full` never reranked: `rerank()` re-checked the
config switch, so `use_reranking=True` did nothing. Lessons: fakes that accept any
call hide missing ones, so assert on what was logged; and check that a feature really
ran before comparing configurations. The review went beyond the listed files (see
`review.md`). The Gemini judge has not been run yet: see `p1-baseline-run`.
