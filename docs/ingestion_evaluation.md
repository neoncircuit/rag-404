# Ingestion evaluation — what to improve before (or instead of) a new parser

**Date:** 2026-12-01 · **Role:** Planner · **Status:** findings only, no code changed.
**Trigger:** OCRia-nano-1 was proposed as a parser (see `docs/architecture.md` → Open questions → Q1). Before adding a parser, this doc records what our current ingestion path gets wrong and which of those problems a layout-aware parser would actually solve.

> Sprint 001 forbids retrieval/generation behaviour changes ("measure first"). Everything below is **candidate input for Sprint 003+**. The human pulls items into the backlog and the current sprint; agents do not start them from this file.

## Current path

```mermaid
flowchart LR
    F[File] --> T{Type}
    T -- .pdf --> P[pypdf extract_text<br/>per page]
    T -- .docx --> D[python-docx<br/>paragraphs only]
    T -- .txt/.md --> X[read text]
    P --> Q{assess_pdf_quality<br/>document average}
    Q -- trigger matched --> O[ocrmypdf force_ocr=True<br/>whole file] --> P2[pypdf re-extract]
    Q -- ok --> L1
    P2 --> L1[Layer 1 content validator]
    D --> L1
    X --> L1
    L1 --> C[Chunk each page/doc<br/>independently]
    C --> E[Embed + Chroma]
```

Relevant code: `src/rag/ingestion.py` (446 lines), `src/rag/ocr.py`, `src/rag/chunker.py` (582 lines), the ingest loop in `src/rag/pipeline.py` (`ingest()`, chunks per `Document`).

## Evidence

All measurements come from one run of pypdf 6.16.2 on `data/samples/1487-1994-sjls-jul-171.pdf` (12-page SJLS case comment, the legal sample). These are extraction observations, not model-performance claims (rule 7 does not apply). To reproduce, run this from the repo root:

```bash
python -c "from pypdf import PdfReader; r=PdfReader('data/samples/1487-1994-sjls-jul-171.pdf'); print(r.pages[2].extract_text()[-900:])"
```

| Observation | Measured |
|---|---|
| Footnotes are appended to the page's body text with no separator | Page 3 ends with footnotes 12–16 inline after the body |
| Font sizes on page 3 (effective, from pypdf `visitor_text`) | body 10.0pt: 2232 chars · footnotes 8.0pt: 768 chars (~25%) · markers 6.4pt: 124 chars |
| Running header/footer glued onto the last footnote line | `...note 1, at 329.` + `Shorter Articles/CommentsSJLS 173` |
| Line-end hyphenation left split (`wit-` / `nessed`) | 8 occurrences across 12 pages |
| Chunks never span a page boundary | `pipeline.ingest()` chunks each page `Document` separately |
| Smart quotes | Fine, 0 U+FFFD characters (an earlier `�` was terminal encoding) |

## Findings

Ranked by expected impact on known failures. Each one is tagged with whether a layout parser such as OCRia-nano-1 would solve it.

### F1 — Footnotes are indistinguishable from body text · high · parser would help, but we can do it now
The backlog's **5→1 faithfulness failure** was blamed on a footnote chunk, but it did not reproduce in the [legal baseline](lessons.md#legal-baseline-2026-12-22). Footnote fragments did still take up context slots there, and in the [newer runs](lessons.md#legal-baseline-judged-with-notes-2026-12-24) one made the full setup mix this case up with another. Footnote text gets chunked with no marker saying what it is, so nothing downstream can tell it apart from body text. Sprint 002's `p2-rerank-fusion` treats the symptom at ranking time, while this is the cause at ingestion time.
- **Fix with no new dependencies:** pypdf `extract_text(visitor_text=...)` exposes font size and y-position. Text below the page's dominant body size, sitting in the lower region, counts as a footnote. Emit those as separate chunks with `metadata["region"] = "footnote"`, so retrieval or the reranker can down-weight them, or the router can exclude them for "principles" queries.
- **Shipped as:** `ingestion.pdf.footnote_detection: false` (2026-12-25, `src/rag/pdf_regions.py`). Footnotes are marked, not hidden: see [Footnotes in PDFs](architecture.md#footnotes-in-pdfs).

### F2 — Running headers/footers pollute chunks · medium · parser would help, but we can do it now
Journal headers, page numbers and article titles repeat on every page and get glued to real sentences, which adds noise to both BM25 and embeddings.
- **Fix:** strip lines that repeat across pages after normalising digits (to handle page numbers) and splitting odd/even pages, or use the y-position from the same visitor as F1.

### F3 — Chunks cannot cross page boundaries · medium · ours regardless
A sentence or clause that runs across a page break gets cut into two weak chunks. This is common in judgments and guidelines.
- **Fix:** concatenate a document's pages with page offsets, chunk the continuous text, and record `page_start` / `page_end` so citations still work. The context assembler and UI read `page`, so keep `page = page_start` for backward compatibility.

### F4 — Line-end hyphenation is not rejoined · low-medium · ours regardless
`wit-\nnessed` gets indexed as two non-words, so exact-term BM25 queries (the reason hybrid search exists here) miss them.
- **Fix:** rejoin `\w-\n\w` where the joined word is lowercase-alphabetic, in the same normalisation step as F2. Leave real hyphenated compounds and dashes alone.

### F5 — DOCX tables are silently dropped · medium · ours regardless
`load_docx` reads only `doc.paragraphs`, which leaves out every table cell. That loses fee schedules, party tables in contracts, and lab values or dosing tables in medical forms, and it logs no warning.
- **Fix:** walk the document body in order, render tables as pipe-delimited rows, and add `metadata["has_tables"]`.

### F6 — OCR overwrites good text layers · medium · ours regardless (only when OCR is enabled)
`create_searchable_pdf` passes `force_ocr=True`, which re-rasterises **every** page. With `trigger: on_warning`, a 50-page PDF with 2 scanned pages loses its 48 good native text pages to OCR-quality text.
- **Fix:** use `skip_text=True`, which OCRs only pages with no text layer, and keep `force_ocr` as an explicit option. The tests already inject `ocr_callable`, so assert on the kwargs.

### F7 — Quality check is document-level and can't see garbage · low-medium · ours regardless
`assess_pdf_quality` averages characters per page, so a broken font encoding that produces long gibberish passes as `ok`. It also can't point OCR at specific pages.
- **Fix:** a per-page report plus a cheap garbage signal (ratio of alphabetic tokens, or the share of tokens found in a small wordlist), feeding page-targeted OCR (pairs with F6).

### F8 — PDF tables and multi-column reading order get flattened · medium · **only a layout parser fixes this properly**
pypdf has no table model, and `extraction_mode="layout"` only pads columns with spaces. This is the one gap that justifies OCRia-nano-1, or any layout model. Revisit it only after Q1 is answered **and** the eval can measure ingestion (see F9).

### F9 — The eval can't see any of this · high (blocks proving any fix)
Every golden-set source in `data/test_documents/` and `tests/fixtures/documents/` is a clean `.txt` file. The only PDF is `data/samples/`, so ingestion quality is invisible to the Sprint 001 baseline. No fix above can be shown to help under rule 7 until it can.
- **Fix:** add PDF-sourced eval items: the SJLS sample plus one PDF with tables and one scanned page (license-clean). Include at least one question whose answer sits in body text with a footnote nearby, which turns the 5→1 case into a regression test.

## What OCRia-nano-1 would and wouldn't solve

```mermaid
flowchart TD
    subgraph Parser["Layout parser would solve"]
        F1p[F1 footnotes] ; F2p[F2 headers/footers] ; F8p[F8 tables / reading order]
    end
    subgraph Ours["Ours regardless of parser"]
        F3o[F3 page-crossing chunks] ; F4o[F4 hyphenation] ; F5o[F5 DOCX tables]
        F6o[F6 OCR overwrite] ; F7o[F7 per-page quality] ; F9o[F9 PDF eval set]
    end
    F9o --> Decide{Q1 answered and<br/>F1/F2 heuristics measured}
    Decide -- heuristics close the gap --> Stop[No new parser]
    Decide -- tables/reading order still hurt --> Spike[OCRia spike, optional extra, default off]
```

Six of the nine findings need fixing whatever parser we use. F1 and F2 can be fixed cheaply with deterministic, dependency-free heuristics. That leaves F8 as the only real case for a new parser.

## Suggested backlog items (for the human and planner to pull in)

Suggested order: F9 first, so every later item can be measured.

| Slug | Finding | Acceptance sketch |
|---|---|---|
| `p2-pdf-eval-fixtures` | F9 | ≥3 PDF-sourced golden items incl. a footnote-adjacent question; eval runner ingests PDFs; results JSON logged |
| `p2-pdf-normalise` | F2, F4 | New module (e.g. `src/rag/pdf_text.py`); flag default off; tests show header removed and `witnessed` rejoined on a fixture; both flag states tested |
| `p2-footnote-region` (built) | F1 | `region` metadata on chunks; flag default off; eval on the footnote question compared against `p2-rerank-fusion` |
| `p2-cross-page-chunking` | F3 | `page_start`/`page_end` metadata; `page` unchanged; citation tests green; `query()`/`query_stream()` parity untouched |
| `p2-docx-tables` | F5 | Table cell text present in loaded content; fixture with a table |
| `p2-ocr-skip-text` | F6, F7 | `skip_text` default, `force_ocr` opt-in; per-page quality report; kwargs asserted via `ocr_callable` |
| (deferred) OCRia spike | F8 | Only after Q1 is answered and the items above are measured |

**Constraints for whoever implements these:** `ingestion.py` (446 lines) and `chunker.py` (582 lines) are already over the ~200-line guideline, so new logic goes in new modules and those files must not grow (rule 13). Ingestion changes still pass Layer 1 validation (rule 5). Every behaviour change ships config-gated and default off (rule 4). Tests use fixtures, never a network call or a real LLM (rule 10).
