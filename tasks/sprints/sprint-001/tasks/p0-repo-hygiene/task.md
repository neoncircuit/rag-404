# Task: Repo hygiene before push

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

The working tree is clean of accidental files, docs no longer contradict the code, and the 3 months of uncommitted work is ready for James to commit and push in logical groups.

## Constraints & Context

- GitHub `main` is still the single 26 May commit; ~95 files changed or untracked since. Push is the human's step (AGENTS.md rule 14) — this task prepares it.
- No code behaviour changes. Docs and ignore rules only.
- `.gitignore` today: `data/embeddings/chroma/` only, so `data/embeddings/diagnose_test/` leaks; `.codebase-memory/` (local code-index cache) is untracked; `.claude/` is ignored entirely, which would also hide template commands/agents/rules.
- Stale docs: `docs/interview_prep.md` names Mistral as the model and says eval is "not yet implemented"; `docs/evaluation.md` says the eval code does not exist and points to `tasks/todo.md`. Eval exists (`src/eval/`, `src/rag/evaluator.py`, `scripts/eval_*.py`); default model is `qwen2.5:7b`.
- `docs/lessons.md` (moved from `tasks/`) has no flow diagram — docs rule in AGENTS.md.
- `_to_delete/` at repo root holds one leftover file from the migration; James deletes it manually.

## Acceptance Criteria

- [ ] `.gitignore`: `data/embeddings/` replaces `data/embeddings/chroma/`; `.codebase-memory/` and `_to_delete/` added; `.claude/` rule narrowed to local-only files (`.claude/settings.local.json`) so shared commands/agents/rules can be committed — confirm with James in handoff.md.
- [ ] `git status --short --untracked-files=all` shows no files under `data/embeddings/` or `.codebase-memory/`.
- [ ] `grep -rn "tasks/todo.md\|tasks/lessons.md" README.md docs/` returns nothing.
- [ ] `docs/interview_prep.md` and `docs/evaluation.md` describe the implemented eval (judges, metrics, scripts) and Qwen 2.5 7B default; `grep -n "Mistral" docs/interview_prep.md` only shows it as a comparison model.
- [ ] `docs/lessons.md` has a mermaid diagram (e.g. the eval → lesson → default-config loop).
- [ ] `python scripts/check.py` exits 0.
- [ ] `handoff.md` lists proposed commit groups with exact file lists (suggested: security layers · OCR · citations/disclaimers UI · eval scripts + Qwen default · privacy/docs · CI/launcher · tasks system + AGENTS.md/CLAUDE.md).

## Plan

1. Fix `.gitignore`, then check `git status` for anything else that shouldn't be committed (logs, DBs, PDFs) and list it in handoff.md.
2. Update the stale docs.
3. Run `python scripts/check.py`; fix failures in scope.
4. Group the diff into commits in handoff.md. Do not commit.

## Status

`done`

## Outcome

Closed 2026-12-02. The backlog was committed as 11 groups (`383a0b1`..`53959ee`) and pushed to `origin/master`, and the working tree is clean. The first review returned CHANGES REQUESTED: the judge model was conflated with the generation model in `docs/interview_prep.md`. The re-review found three more issues: CLAUDE.md referenced a `.claude/` directory that doesn't exist (CLAUDE.md was trimmed to match), a stale `tasks/todo.md` path in the new ingestion doc, and `review.md` missing from the commit groups. Final PASS: 130/130 paths covered, `scripts/check.py` exit 0 (406 passed). Lessons: rerun commit-coverage checks after any late file lands. Keep coder and reviewer in separate sessions; opencode filled both roles on the final pass. Still open from the re-review (not fixed): `.envrc` has no `eol=lf` rule, and `check.py` calls bare `pytest`/`ruff`.
