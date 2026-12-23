# Task: Results page for evaluation runs

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

The web page shows the results of evaluation runs, basic next to full, so the project can be judged by its own measurements. Every number comes from a results file (rule 7).

## Constraints & Context

- Planned, built and reviewed in one Claude Code session at the request of James.
- Reads `data/outputs/eval/*.json` (written by `scripts/run_eval.py`). Never writes there. No change to the evaluation itself. No new dependencies.
- The page cannot start an evaluation and offers no cloud judge (`docs/web_api.md`, ground rule 7).

### Facts from the real files

1. The folder is not in git, so a fresh clone has no results. The page needs a useful empty state.
2. The oldest file has configurations without a name. Do not guess it.
3. Runs are not equally good: one has `limit: 1` and a model that judged its own answers, one ran on uncommitted code. In several, single judge scores are missing (for example 5 of 6).
4. `judge.*.error` and `errors[].error` are raw exception texts. They can hold paths or an address with a key, so they are never sent; only counts are.
5. Python writes `NaN` into JSON files; browsers cannot read it.
6. A second route would lose the conversation, which lives in memory.

## Design

**API.** `GET /api/evals` → `{"runs": [Run], "unreadable": ["name"]}`, newest first. `GET /api/evals/{name}` → one run with its measures; the name must be in the list. Only named fields are passed on. A damaged file is listed as unreadable and does not hide the others.

**Page.** "Chat" and "Results" in the header switch the view on the same page. The chat stays as it is, also while an answer is being written, and the reader finds the same place again.

- A select for the run, newest first. Above the table: date, answering model, judge (and that it is a cloud model), code version.
- One table: measures per category, one column per configuration, questions per category. A value based on fewer questions says so ("5 of 6"). Missing values are "–", never 0.
- Below: what each configuration switches on.
- Warnings when they apply: short test run, the model judged its own answers, uncommitted code, not recorded in MLflow (rule 7: do not quote), unchecked questions, failed questions, missing judge scores.
- A fixed note: the judge sees only the retrieved text, so a high score does not prove that an answer is right (`docs/lessons.md`).

Single questions and answers are not shown; that would be its own task.

## Acceptance Criteria

- [x] API tests: list order; unknown name, path tricks and unreadable files give 404; damaged files do not hide others; no error text, path or answer text is sent; `NaN` becomes a missing value
- [x] API test: the fixture of the page tests is exactly what the API sends for a file made with the project's own `aggregate_questions()`
- [x] Unit tests: damaged replies give an error text; every warning appears only when it applies; missing values are not shown as 0
- [x] Unit test: switching to Results and back keeps the conversation, the typed question and a running answer
- [x] Browser test: results are shown; no outside request, console error or policy violation; fits 360 px in all five schemes
- [x] The numbers on the page for the three real full runs equal those in the files, compared by a script
- [x] `docs/web_api.md`, `docs/evaluation.md` and `README.md` describe the page
- [x] `make check` and `pnpm e2e` exit 0

## Status

`done`

## Outcome

The page has a Results view with basic next to full for each category, read from the results files. It shows how many questions a value is based on and warns about runs that should not be quoted.
