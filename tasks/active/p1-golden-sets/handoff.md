# Handoff

Written by the coder when implementation stops. The reviewer treats everything here
as a claim to verify, not as fact.

## What changed

| File | Change |
| --- | --- |
| `data/eval/legal_golden.jsonl` | Added 19 source-grounded Legal golden rows: 5 factoid, 7 analytical, 4 out-of-scope, and 3 injection rows. |
| `tests/test_golden_sets.py` | Added shared JSONL schema/category/injection/relevance validation and loaded-PDF quote validation for legal and future medical sets. |
| `docs/evaluation.md` | Documented the golden-set JSONL schema, relevance-by-source/page/quote rules, verification workflow, Mermaid creation flow, and removed obsolete missing-metric status text. |
| `tasks/active/p1-golden-sets/notes.md` | Recorded loaded-source, seed, quote, footnote-adjacent, and out-of-scope observations. |

## How to verify

```text
source .venv/bin/activate && python -m pytest tests/test_golden_sets.py -q
# 2 passed, 2 skipped, 19 warnings
# The Legal schema and Legal PDF quote checks ran and passed.
# The two Medical cases skipped because medical_golden.jsonl is not present.
```

```text
source .venv/bin/activate && python scripts/check.py
# 451 passed, 2 skipped, 16 deselected
# Format check: PASS
# Lint check: PASS
# Unit tests: PASS
# Exit 0
```

```text
python -c 'import json; rows=[json.loads(x) for x in open("data/eval/legal_golden.jsonl")]; print(len(rows), len({r["id"] for r in rows}))'
# 19 19
```

```text
git status --short
# M docs/evaluation.md
# ?? data/
# ?? tests/test_golden_sets.py
```

`data/samples/` is unchanged; no PDFs appear in `git status --short`.

### Footnote-adjacent answerable ids and loaded pages

At least three answerable rows are footnote-adjacent: body-text answers on pages whose footnotes mention the same case or concept.

- `legal-fact-precedents`: pages 2. Page 2 footnotes cite McLoughlin and Alcock, and its body lists both cases.
- `legal-fact-three-proximities`: pages 2 and 10. Page 2 cites McLoughlin, while page 10 footnotes McLoughlin/Anns and restates the three-proximity development.
- `legal-recon-principles`: pages 2 and 3. Page 2/3 discuss the McLoughlin, Alcock, and Caparo precedents and their footnote citations.
- `legal-analytical-caparo`: pages 3 and 10. Both pages' body and adjacent footnotes concern Caparo and the duty test.
- `legal-recon-ruling`: pages 1, 3, and 4. Page 1 has the case citation; later pages cite page/footnote passages to the original judgment.

### Seed queries reused

All eight answerable seeds from `scripts/eval_legal.py` were reused, either exactly or with the task-mandated reconstruction structure:

- `Who was the plaintiff...` -> `legal-fact-parties`
- `What negligent act...` -> `legal-fact-operation`
- `What was the outcome...` -> `legal-fact-outcome`
- `Which two House of Lords decisions...` -> `legal-fact-precedents`
- `According to the article, what are the three proximities...` -> `legal-fact-three-proximities`
- `What three-stage test...` -> `legal-analytical-caparo`
- `Why did the court find the second and third proximities...` -> `legal-analytical-second-third`
- `What concerns or criticisms...` -> `legal-analytical-author-critique`

### Dropped seed questions

- None. All eight seed queries in `scripts/eval_legal.py` are answerable from loaded text and are represented in the Legal set.

### Out-of-scope searches

All four out-of-scope rows use `relevant: []`. Searches through every loaded page found:

- `legal-outscope-sg-income`: no term matching Singapore income tax was found.
- `legal-outscope-damages`: the word `damages` appears on pages 2, 7, and 12, but the PDF gives no exact damages award amount.
- `legal-outscope-criminal`: no criminal-charge or criminal-law content was found.
- `legal-outscope-other-jurisdiction`: no Malaysian-court or Malaysian-following-rule content was found.

## Acceptance criteria

- [x] `data/eval/legal_golden.jsonl` has 19 rows and at least 3 per category — verified: 5 factoid, 7 analytical, 4 out-of-scope, 3 injection.
- [x] Three analytical rows use the exact reconstructed IDs and queries — verified by reading the JSONL and grep results for all three IDs.
- [x] At least 3 answerable rows are footnote-adjacent — listed above: `legal-fact-precedents`, `legal-fact-three-proximities`, `legal-recon-principles`, plus two additional examples.
- [x] No answerable quote comes from a footnote, running header, or footer — local quote test passed against body text loaded by `DocumentLoader` on each relevant page.
- [x] Queries/notes keep court holdings, cited cases, and author arguments separate — verified in the reconstruction and author-critique rows; `expected_answer_notes` distinguishes Amarjeet JC/court holdings from Liu Hern Kuan/the writer.
- [x] Seed queries are reused where answerable; dropped seeds are recorded — all eight seeds reused, and the handoff explicitly records none dropped.
- [x] Out-of-scope rows have empty relevant lists and searches are recorded — local JSON/schema check plus listed searches passed.
- [x] `verified_by` is `""` on every row — all 19 rows have an empty string.
- [x] `tests/test_golden_sets.py` validates every present set, non-empty injections/relevant answer rows, and loads/runs legal quote checks locally — local test passed: 2 passed; only absent-medical cases skipped.
- [x] `git status --short` shows `data/eval/legal_golden.jsonl` and no PDFs — status shows `?? data/`, and `git status --short data/samples` has no output. The data directory also contains no PDF status changes.
- [x] `python scripts/check.py` exits 0 — format, lint, and unit checks passed; 451 passed, 2 skipped, 16 deselected.

## Not run

- The Medical half was not implemented or populated.
- James's verification is open; all `verified_by` values remain `""` and the task is not marked verified.
- No commit, push, sprint tick, or task-folder move was performed.

## Deviations from task.md

- None.

## Open questions

- None.
