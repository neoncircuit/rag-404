# Handoff: p2-footnote-region

## Changed

- `src/rag/pdf_regions.py` (new): finds footnotes by font size, position and footnote number. Config `ingestion.pdf.footnote_detection`, default off.
- `ingestion.py` calls it for PDFs that did not go through OCR (7 lines more). The quality check counts pages, because a page can now have two parts.
- The model reads a line before a footnote, on both question paths and in summaries. The text shown as a source does not have it.
- API: `Source.region` is `"footnote"` or null. The page shows "footnote" in the source list.
- Evaluation results record the switch, and the results page names it.
- `tests/pdf_factory.py` (new): writes small PDFs for tests. No new dependencies.
- Docs: `architecture.md`, `web_api.md`, `ingestion_evaluation.md`, `lessons.md`, `README.md`.

## Run

- `make check` exit 0: 982 Python, 206 page tests. `pnpm e2e`: 16 passed.
- About 230 answers on Ollama: see `notes.md`.
- Sample article: 10 of 12 pages split, no character lost.

## Not run

- Any other real PDF with footnotes. The rules were built on one article and made-up pages.
- Summaries of a whole document with a real model, only with a fake one.
- The legal baseline with the judge.
- The backlog item asked for a comparison with `p2-rerank-fusion`, which is not built.

## Known limits

- The upload preview shows footnotes after the main text of the page when the switch is on.
- `documents_loaded` in the MLflow log counts the footnotes of a page as one more document.
