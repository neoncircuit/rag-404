# Task: Baseline eval run (basic vs full)

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

Recorded baseline numbers for `basic` and `full` on both domains, so Sprint 002's fixes have something honest to beat.

## Constraints & Context

- Needs live Ollama (`qwen2.5:7b`) in WSL with GPU (`OLLAMA_NUM_GPU=99`), MLflow container up, Gemini judge key in `.env`.
- Run, don't fix: no pipeline changes in this task (sprint constraint).
- Record whether the footnote failure (full features, `legal-recon-principles` and the other footnote-adjacent rows) reproduces on the bigger set. The original query wording is lost, so report this as the same failure mode, not the same query — either outcome is a finding.

## Acceptance Criteria

- [ ] Results JSON exists in `data/outputs/eval/` for legal and medical, each with `basic` and `full`.
- [ ] Matching MLflow runs exist under experiment `rag-404` (run IDs listed in handoff.md).
- [ ] `docs/lessons.md` has a new dated section: table of per-category scores basic vs full per domain, and whether the 5→1 footnote case reproduced.
- [ ] Any judge failures/429s and retries during the run are reported in handoff.md.

## Plan

1. `./run.sh --check`, confirm MLflow reachable.
2. Run legal then medical.
3. Write up in `docs/lessons.md`.

## Status

`todo`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
