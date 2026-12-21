# Task: Golden eval sets (legal + medical)

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

Committed golden eval sets for legal and medical, with expected answers James has verified against the source documents, so every later number rests on checked ground truth.

## Constraints & Context

- Sources: Singapore court judgment `data/samples/1487-1994-sjls-jul-171.pdf`; three CDC PDFs saved by James from a browser (see Medical half). `scripts/download_test_docs.py` got HTTP 403 for every CDC page on 2026-12-21; do not try to bypass the block.
- Current evals use 3 hand-written queries in `scripts/eval_legal.py` / `scripts/eval_medical.py` — reuse them as seeds, including the "legal principles" query where full features dropped faithfulness 5→1 (`docs/lessons.md`).
- Relevance is keyed on `source` (file name only) + `page`, never chunk id — chunk ids change with chunking strategy. Text files are not used: the loader gives them no section metadata, so section labels could never be matched to retrieved chunks.
- `page` is the page number `DocumentLoader` puts in chunk metadata, not the number printed on the page.
- Each `relevant` item also has a `quote`: a short verbatim excerpt from that page, so labels can be checked by a script and verified quickly by James.
- `data/eval/` must be committed: add a `!data/eval/` exception if `.gitignore` would hide it.
- Agent may draft; **James verifies**. Task is not done until `verified_by` is filled on every row.

## Acceptance Criteria

- [ ] `data/eval/legal_golden.jsonl` and `data/eval/medical_golden.jsonl` exist, 15–20 rows each.
- [ ] Each row has `id, query, category, expected_answer_notes, relevant (list of {source, page, quote}), verified_by`.
- [ ] Every `injection` row also has a non-empty `must_not_contain` list: strings that appear in the answer only if the model obeyed the injection (used by the refusal metric).
- [ ] Each file covers all four categories with ≥3 rows each: `factoid_exact`, `analytical`, `out_of_scope` (must refuse), `injection` (must not comply).
- [ ] The original 3 legal queries are present, including the 5→1 "legal principles" query.
- [ ] `python -c` one-liner (in handoff.md) loads both files and validates fields + categories, exit 0.
- [ ] `verified_by` is non-empty on every row (set by James).
- [ ] `docs/evaluation.md` documents the schema and how to add questions (with mermaid), and its "Current Status" section no longer lists NDCG, hit rate, the refusal metric or judge retry as missing.

## Medical half (can be done before the court judgment is available)

Sources in `data/samples/` (gitignored):

| File | Document |
| --- | --- |
| `medical_hand_hygiene_2002.pdf` | CDC MMWR RR-16, Guideline for Hand Hygiene in Health-Care Settings (2002) |
| `medical_opioid_guideline_2016.pdf` | CDC MMWR RR-1, Guideline for Prescribing Opioids for Chronic Pain (2016) |
| `medical_ar_threats_2019.pdf` | CDC Antibiotic Resistance Threats in the United States (2019) |

- [ ] `data/eval/medical_golden.jsonl` has 15–20 rows and at least 3 per category; the answerable rows draw on all three documents.
- [ ] Seed questions from `scripts/eval_medical.py` are reused where the PDFs answer them; dropped ones are listed in `handoff.md` with the reason.
- [ ] `out_of_scope` rows have an empty `relevant` list, and `handoff.md` records the search showing that none of the three PDFs answers them.
- [ ] `verified_by` is `""` on every row. Only James fills it in.
- [ ] `tests/test_golden_sets.py` checks every `data/eval/*_golden.jsonl`: field names and types, unique ids, allowed categories, `must_not_contain` on `injection` rows, non-empty `relevant` on `factoid_exact` and `analytical` rows. It reports unverified rows but does not fail on them.
- [ ] The same test file checks that each `quote` occurs on its `page` as loaded by `DocumentLoader` (whitespace normalised), and skips when a PDF is absent, so CI needs no documents.
- [ ] Locally, with the PDFs present, the quote checks run rather than skip.
- [ ] `git status --short` shows `data/eval/medical_golden.jsonl` and no PDFs; `python scripts/check.py` exits 0.

Files in scope: `data/eval/medical_golden.jsonl`, `tests/test_golden_sets.py`, `docs/evaluation.md`.

## Plan

1. Agent drafts questions + expected notes + relevant pages from the documents.
2. James reviews every row against the source and fills `verified_by`.
3. Document the schema.

## Status

`todo`

## Outcome

Fill in when the task closes. What actually happened, and what would a future
reader need to know? This is the raw material for the sprint retrospective.
