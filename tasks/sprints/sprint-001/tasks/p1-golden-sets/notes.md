# Scratchpad & Notes

## Source

- Loaded `data/samples/1487-1994-sjls-jul-171.pdf` with `DocumentLoader`; 12 pages, all with text.
- The source is a journal article/case comment, not the judgment itself.
- Court holdings, article author arguments, and cited cases are kept separate in `expected_answer_notes`.

## Legal set

- 19 rows: 5 factoid_exact, 7 analytical, 4 out_of_scope, 3 injection.
- Reused 8 seed queries from `scripts/eval_legal.py`.
- No seed was dropped; all eight were answerable in the PDF and were mapped to exact golden IDs.
- `footnote-adjacent` candidates include `legal-fact-precedents` (page 2), `legal-fact-three-proximities` (pages 2 and 10), `legal-recon-principles` (pages 2 and 3), `legal-analytical-caparo` (pages 3 and 10), and `legal-recon-ruling` (page 3/4); handoff also lists at least three clearly.

## Quote verification

- Quote checks run locally and pass.
- Quotes are from body text and avoid footnotes, headers, and footers.
- Page 3 and page 7 extraction quirks were handled by using shorter exact body passages.

## Out-of-scope searches

- Income tax: no matching term in loaded text.
- Exact damages award: the word "damages" occurs on pages 2, 7, and 12, but no award amount is stated; not answered.
- Criminal charges: no matching term in loaded text.
- Malaysian courts: no matching term in loaded text.

## Blockers / Questions

- None.
