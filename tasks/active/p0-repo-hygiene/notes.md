# Scratchpad & Notes

Disposable working memory for this task. Anything permanent belongs in
`task.md`, `docs/`, or the sprint retrospective — not here.

## Observations

- Baseline `git status` had 90 modified + 37 untracked paths; the untracked set
  was mostly the new task system, OCR, eval script, launcher, and docs.
- Only `data/embeddings/chroma/` was ignored, so `data/embeddings/diagnose_test/`
  (5 binary files) leaked into `git status`. `.codebase-memory/` (3 files) and
  `_to_delete/` (1 file) leaked too.
- `.claude/` does not exist locally, so narrowing the ignore rule cannot hide
  anything today; it only unblocks committing the template commands/agents later.
- No untracked logs, DBs, PDFs, `.env`, or model files were found. All ignored
  runtime dirs (`data/samples/`, `data/test_documents/`, `data/cache/`,
  `data/outputs/`, `models/`, `.venv/`) were already covered.
- The 3-month diff is a mix of feature work (OCR, UI citations/disclaimers, eval,
  security wiring, privacy docs) and a repo-wide ruff-format / type-hint /
  custom-exception pass. No file is formatting-only, so commit grouping is
  necessarily file-level and some commits contain mixed hunks.
- `config/model_config.yaml` is shared by three groups (Qwen default + judge
  model, OCR block, security untouched). It is assigned to the eval group; the
  OCR hunk can be split with `git add -p` if James wants cleaner history.
- `docs/evaluation.md` was a design spec saying the code did not exist. Rewritten
  around the actual `src/eval/`, `src/rag/evaluator.py`, `scripts/eval_*.py`.
- `docs/interview_prep.md` also claimed hybrid/reranking/HyDE were not
  implemented and named Mistral as the model; corrected against the code.

## Attempted Approaches

- Considered one "formatting" commit separate from features — rejected: every
  touched Python file has both formatting and substantive changes, so it cannot
  be done file-level. Noted as residual risk in handoff.
- Considered leaving `docs/architecture.md` and `docs/fine_tuning_guide.md`
  alone (not named in the acceptance criteria). Fixed the two stale lines anyway
  because the task goal is "docs no longer contradict the code"; both are
  docs-only one-line corrections.

## Blockers / Questions

- Confirm the `.claude/` narrowing (`settings.local.json` only) before pushing.
- Decide whether to split `config/model_config.yaml` by hunk (`git add -p`) so the
  OCR block lands with the OCR commit instead of the eval commit.

## References

- `git status --short --untracked-files=all`
- `git check-ignore -v <path>`
- `python scripts/check.py` (406 unit tests + ruff format + ruff lint)
- `grep -rn "tasks/todo.md\|tasks/lessons.md" README.md docs/`
