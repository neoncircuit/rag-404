# Task: Summaries, collections and models through the API

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

The API offers what the page still lacks compared with Streamlit: document summaries, collections and model choice. A summary covers the whole document and passes all four safety layers.

## Constraints & Context

- Planned, built and reviewed in one Claude Code session at the request of James.
- API only. The page follows in `p5-web-library`. Streamlit keeps working until `p5-retire-streamlit`.
- No new dependencies. Both backends (rule 3).

### What was wrong

1. `summarize_document()` stops after 20 batches of 10 chunks, without saying so. `get_all_chunks()` also stops at 1,000 chunks, before sorting them.
2. Summaries skip layers 2 to 4, although rule 5 asks for all layers on every path.
3. `OllamaClient` never sets a context size, so Ollama cuts longer prompts silently. Twenty partial summaries of up to 512 tokens do not fit in 4,096 tokens.
4. Ollama lists embedding models, which cannot answer (`nomic-embed-text` is installed here), and cloud models, which would send document text to an outside server (rules 1 and 2).
5. If the default model is not installed, the pipeline cannot be built, so choosing another model must work without a pipeline.
6. `switch_collection()` creates a missing collection, so a typing error would look like an empty collection.

## Design

**Summary** (`src/rag/summarizer.py`, moved out of `pipeline.py`):

- Every chunk of the document is read. Sections are filled up to what fits in the model's context. Partial summaries are combined in as many rounds as needed.
- Layer 2 filters every chunk, without the limit of five that is meant for questions. If parts are left out, a warning says how many. If all are, the summary is blocked.
- Layer 3 wraps the document text and the partial summaries, because those also come from the document.
- Layer 4 checks the final text. The topic check does not apply, because there is no question.
- Returns an `AnswerStream`, as `query_stream()` does, with progress. It can be stopped at any token.

**API** (`docs/web_api.md`): `POST /api/documents/{id}/summary`, `/api/collections`, `/api/models`. Everything that changes something takes the job lock.

- The chosen collection and model last until the API restarts, as in Streamlit.
- Cloud models are never listed or loaded, in Streamlit either.

## Acceptance Criteria

- [x] Unit test: every chunk of a document with more than 1,000 chunks reaches the model, in order, and no prompt is larger than the context allows
- [x] Unit tests: a chunk with an injection does not reach the model and a warning counts it; all chunks dropped gives an error; document text and partial summaries are wrapped; layer 4 can fail a summary
- [x] Unit test: closing the stream stops the model during the first section
- [x] API tests: summary events in order with progress; unknown document 404 without a model; busy 409; errors as events; lock free afterwards
- [x] API tests: collections list, create, switch, delete; existing name, unknown name, current one and unusable names refused; switching never creates
- [x] API tests: only installed models that can answer are listed; unknown names 404; no path sent; choosing works when the default model is missing; llama.cpp goes back to the old model if the new one fails
- [x] Unit test: cloud models are neither listed nor loaded
- [x] Real trial with `qwen2.5:7b`: a document with more than 200 chunks; a fact from the end is in the summary; prompts are not cut by Ollama
- [x] `docs/web_api.md`, `docs/architecture.md` and `docs/lessons.md` match
- [x] `make check` and `pnpm e2e` exit 0

## Status

`done`

## Outcome

Summaries read the whole document and pass all four safety layers. The API lists, creates, switches and deletes collections, and lists and switches models. The page can now replace what Streamlit still does (`p5-web-library`).
