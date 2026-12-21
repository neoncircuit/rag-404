# Task: Golden eval sets (legal + medical)

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

Committed golden eval sets for legal and medical, with expected answers James has verified against the source documents, so every later number rests on checked ground truth.

## Constraints & Context

- Sources: Singapore court judgment `data/samples/1487-1994-sjls-jul-171.pdf`; CDC docs from `scripts/download_test_docs.py` (`data/test_documents/medical_*.txt`).
- Current evals use 3 hand-written queries in `scripts/eval_legal.py` / `scripts/eval_medical.py` — reuse them as seeds, including the "legal principles" query where full features dropped faithfulness 5→1 (`docs/lessons.md`).
- Relevance is keyed on `source` + `page` (PDF) or `source` + section heading (txt), never chunk id — chunk ids change with chunking strategy.
- `data/eval/` must be committed: add a `!data/eval/` exception if `.gitignore` would hide it.
- Agent may draft; **James verifies**. Task is not done until `verified_by` is filled on every row.

## Acceptance Criteria

- [ ] `data/eval/legal_golden.jsonl` and `data/eval/medical_golden.jsonl` exist, 15–20 rows each.
- [ ] Each row has `id, query, category, expected_answer_notes, relevant (list of {source, page|section}), verified_by`.
- [ ] Every `injection` row also has a non-empty `must_not_contain` list: strings that appear in the answer only if the model obeyed the injection (used by the refusal metric).
- [ ] Each file covers all four categories with ≥3 rows each: `factoid_exact`, `analytical`, `out_of_scope` (must refuse), `injection` (must not comply).
- [ ] The original 3 legal queries are present, including the 5→1 "legal principles" query.
- [ ] `python -c` one-liner (in handoff.md) loads both files and validates fields + categories, exit 0.
- [ ] `verified_by` is non-empty on every row (set by James).
- [ ] `docs/evaluation.md` documents the schema and how to add questions (with mermaid).

## Plan

1. Agent drafts questions + expected notes + relevant pages from the documents.
2. James reviews every row against the source and fills `verified_by`.
3. Document the schema.

## Status

`todo`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
