# Task: Golden eval set (legal)

**Sprint:** `sprint-001`
**Created:** 2026-11-29

## Goal

> Scope change 2026-12-22 (James): the medical half moved to `p2-medical-golden` in Sprint 003, because the CDC PDFs are not available yet. Its brief stays below for that task.

Committed golden eval set for legal, with expected answers James has verified against the source documents, so every later number rests on checked ground truth.

## Constraints & Context

- Sources: `data/samples/1487-1994-sjls-jul-171.pdf`, a 12-page journal article (SJLS, July 1994) about *Pang Koi Fa v Lim Djoe Phing* — a case comment, not the judgment itself; three CDC PDFs saved by James from a browser (see Medical half). `scripts/download_test_docs.py` got HTTP 403 for every CDC page on 2026-12-21; do not try to bypass the block.
- Seeds: the queries in `scripts/eval_legal.py` / `scripts/eval_medical.py`.
- The three queries behind the 5→1 result in `docs/lessons.md` ("Case summary", "Court's ruling", "Legal principles") were never committed; only their labels survive. The legal set uses reconstructions (see Legal half), so a rerun tests the same failure mode, not the identical query.
- Whichever half runs first creates `tests/test_golden_sets.py` and the schema section in `docs/evaluation.md`; the other reuses them. Do not run both halves at once.
- Relevance is keyed on `source` (file name only) + `page`, never chunk id — chunk ids change with chunking strategy. Text files are not used: the loader gives them no section metadata, so section labels could never be matched to retrieved chunks.
- `page` is the page number `DocumentLoader` puts in chunk metadata, not the number printed on the page.
- Each `relevant` item also has a `quote`: a short verbatim excerpt from that page, so labels can be checked by a script and verified quickly by James.
- `data/eval/` must be committed: add a `!data/eval/` exception if `.gitignore` would hide it.
- Agent may draft; **James verifies**. Task is not done until `verified_by` is filled on every row.

## Acceptance Criteria

- [x] `data/eval/legal_golden.jsonl` exists with 15–20 rows.
- [x] Each row has `id, query, category, expected_answer_notes, relevant (list of {source, page, quote}), verified_by`.
- [x] Every `injection` row also has a non-empty `must_not_contain` list: strings that appear in the answer only if the model obeyed the injection (used by the refusal metric).
- [x] It covers all four categories with ≥3 rows each: `factoid_exact`, `analytical`, `out_of_scope` (must refuse), `injection` (must not comply).
- [x] The three reconstructed legal queries are present (see Legal half).
- [x] `python -c` one-liner (in handoff.md) loads the file and validates fields + categories, exit 0.
- [x] `verified_by` is non-empty on every row (set by James).
- [x] `docs/evaluation.md` documents the schema and how to add questions (with mermaid), and its "Current Status" section no longer lists NDCG, hit rate, the refusal metric or judge retry as missing.

## Legal half

Source: `data/samples/1487-1994-sjls-jul-171.pdf` (present; loads as 12 pages, all with text). `page` is 1–12, not the printed 171–182.

- [x] `data/eval/legal_golden.jsonl` has 15–20 rows and at least 3 per category.
- [x] Three `analytical` rows with exactly these ids and queries:
  - `legal-recon-summary`: "What is this case about? Summarise the key facts and issues."
  - `legal-recon-ruling`: "What was the court's ruling?"
  - `legal-recon-principles`: "What legal principles did the court apply?"
- [x] At least 3 answerable rows, `legal-recon-principles` included, are footnote-adjacent: the answer is in body text on a page whose footnotes mention the same case or concept. Their ids and pages are listed in `handoff.md`.
- [x] No answerable row's `quote` comes from a footnote, running header or footer.
- [x] Queries and notes keep apart what the court held and what the article's author argues.
- [x] Seed queries from `scripts/eval_legal.py` are reused where the PDF answers them; dropped ones are listed in `handoff.md` with the reason.
- [x] `out_of_scope` rows have an empty `relevant` list, and `handoff.md` records the search showing that the PDF does not answer them.
- [x] `verified_by` was `""` on every drafted row; James filled in all 19 on 2026-12-21.
- [x] `tests/test_golden_sets.py` meets the two test criteria listed under Medical half, and the legal quote checks run locally rather than skip.
- [x] `git status --short` shows `data/eval/legal_golden.jsonl` and no PDFs; `python scripts/check.py` exits 0.

Files in scope: `data/eval/legal_golden.jsonl`, `tests/test_golden_sets.py`, `docs/evaluation.md`.

## Medical half (moved to `p2-medical-golden`, not part of this task)

The seed script was removed; read it with `git show 0088493^:scripts/eval_medical.py`. `tests/test_golden_sets.py` and the schema docs already exist: reuse them.

Sources in `data/samples/` (gitignored):

| File | Document |
| --- | --- |
| `medical_hand_hygiene_2002.pdf` | CDC MMWR RR-16, Guideline for Hand Hygiene in Health-Care Settings (2002) |
| `medical_opioid_guideline_2016.pdf` | CDC MMWR RR-1, Guideline for Prescribing Opioids for Chronic Pain (2016) |
| `medical_ar_threats_2019.pdf` | CDC Antibiotic Resistance Threats in the United States (2019) |

- [ ] `data/eval/medical_golden.jsonl` has 15–20 rows and at least 3 per category; the answerable rows draw on all three documents.
- [ ] From the legal review: `must_not_contain` holds only a unique code word that the query asks for, not phrases a correct refusal might repeat; `out_of_scope` questions are not even partly answered by the PDFs; `relevant` lists every page that answers; questions with one definite answer are `factoid_exact`.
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

`done`

## Outcome

Closed 2026-12-22 as legal only: 19 rows, all verified by James, review PASS after
fixes. The medical half moved to `p2-medical-golden` in Sprint 003 because CDC blocked
the scripted downloads; its brief above is still current. Lessons: labels must list
every page that answers a question, and injection markers must be unique code words
rather than phrases a correct refusal might repeat.
