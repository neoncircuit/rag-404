# Handoff: p2-judge-reference

## What changed

| File | Change |
| --- | --- |
| `config/prompt_templates.yaml` | New prompts `judge_completeness_notes` and `judge_correctness`; the others are unchanged |
| `src/rag/evaluator.py` | `notes` argument, correctness, one loop for all criteria (316 → 308 lines) |
| `src/eval/` | `judge_errors.py` (new) sorts HTTP errors for both cloud judges; 503 and 529 are retried; runner saves `text` per chunk and `judge.uses_notes`; empty notes stop the run |
| `src/handlers/error_handler.py` | `JudgeUnavailableError` |
| `apps/frontend-ts/lib/eval-view.ts` | Correctness line, warning for runs judged without notes |
| Tests, `docs/` | New `tests/test_judge_reference.py`; evaluation, lessons, architecture, privacy, interview prep |

## How to verify

- New tests first: 13 failed because the behaviour was missing, 4 passed (errors that must not change). Page: 3 failed first.
- `make check`: exit 0 (801 Python tests, 205 page tests). `pnpm e2e`: 16 passed.
- **Stored baseline answers, judged again** with local `qwen2.5:7b` (72 answers, 3 runs, no MLflow, so not quotable outside this file):
  - 11 answers that `docs/lessons.md` names as wrong and that can be identified by run: all score 1 to 3 for correctness. Their old completeness was 4, 5 or missing.
  - *Caparo* in `full` scores 2 in all three runs, in `basic` 5.
  - It is too strict in places: `legal-fact-parties` and `legal-fact-outcome` in `basic` are right but got 2 or 3 in five of six answers, mostly for true details the notes do not mention.
- **Short real run** (`limit=1`, both setups, local judge, results in a temporary folder): 0 judge failures, four scores per judged question, text for every chunk. The API reads the new file without sending the text, and still reads the four older files. Checksums of the real audit log and app log did not change.

## Not run

- A real 503 or 529; the errors are fakes with the fields of the real packages.
- Any cloud judge with the new prompts.
- The full legal baseline. Old and new completeness cannot be compared until it is run again.

## Deviations from task.md

None.
