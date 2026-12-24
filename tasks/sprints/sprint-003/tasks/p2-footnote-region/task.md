# Task: Keep footnotes apart from the main text

**Sprint:** `sprint-003`
**Created:** 2026-12-25

## Goal

With `ingestion.pdf.footnote_detection: true`, the footnotes of a PDF page become chunks of their own with `region: "footnote"`, and the model and the user can see that a source is a footnote. In all three `full` runs of the legal baseline, footnote 17 (about *Ochoa*, another case) was read as part of this case (`docs/lessons.md`).

## Constraints & Context

- pypdf gives the size and position of each piece of text, so no new dependency (`docs/ingestion_evaluation.md`, F1). In the sample article, body text is 10 pt, footnotes are 8 pt and below the last body line.
- Default off (rule 4), both question paths the same (rule 5).
- **Footnotes stay searchable.** A trial without them lost all four questions that only a footnote answers. A trial that keeps them apart found the same pages as before and all four.
- When in doubt, change nothing: no small text below the body, or no footnote number in it, means the page stays as it is. No character of the text may be lost.
- OCR text has no reliable font sizes: leave it alone.
- `pipeline.py` has at most 732 lines (rule 13); `ingestion.py` is over 200 lines too, so the work goes in a new module.
- Real checks with local Ollama only. No cloud judge.

## Acceptance Criteria

- [x] On a generated PDF, footnotes become their own document with the page number and `region: "footnote"`; headers, raised numbers in the body and pages without footnotes stay in the body
- [x] On the sample article, pages 1 to 7 and 10 to 12 are split and pages 8 and 9 are not; the characters are the same as before
- [x] Flag off or missing: documents, prompts and stored metadata as before
- [x] The context names a footnote as such on both question paths; other sources read as before
- [x] The quality check and the upload preview still count pages, not documents
- [x] The page shows "footnote" on such a source
- [x] Evaluation results record the switch
- [ ] Real run on Ollama: `full` no longer tells the *Ochoa* story as this case in three runs of `legal-recon-summary`; the other golden questions are read for new mistakes
- [x] `make check` and `pnpm e2e` pass

## Plan

1. Failing tests, with a PDF made in the test.
2. `src/rag/pdf_regions.py`, hook in `load_pdf()`, label in `format_context()`.
3. API field, page, evaluation settings, docs.
4. Real run, review.

## Status

`done`

## Outcome

Footnotes are found, marked and still searchable. A fact that stands only in a footnote is now found (0 of 10 answers right before, 10 of 10 after). **The main goal is not met:** the broad summary question still gets the *Ochoa* story. James decided to keep the feature, off by default.
