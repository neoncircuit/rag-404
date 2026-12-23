# Task: Add, preview, list and delete documents through the API

**Sprint:** `sprint-002`
**Created:** 2026-12-23

## Goal

The API can preview, add, list and delete documents, so the next task can build the page for it. One file counts as one document, and a deleted document can no longer be found.

## Constraints & Context

- Read `AGENTS.md`, `docs/web_api.md` (already updated for this task), then this file.
- **No copies of the repo or of `.venv`**, and no worktrees.
- Backend only, plus one line in `next.config.ts`. No page changes. Summaries, collections and models come later in `p5-api-library`; do not add them.
- Streamlit must keep working: it calls `pipeline.ingest()` and deletes directly through the vector store.
- No change to how answers are found or written, except the keyword index bug below. `query()` and `query_stream()` stay at parity.
- `src/rag/pipeline.py` must not grow (777 lines). No new dependencies; `python-multipart` is not needed.
- Never read or print `.env`. Never touch James' files in `data/` and `models/`: tests and trials use a temporary folder and port 8416. Stop only processes you started, by process id.

### Facts measured by the planner (no need to repeat the research)

1. **A PDF is stored as one document per page.** The sample judgment (12 pages, 118 chunks) is listed as 12 documents, so deleting "it" removes one page. The cause: `Document.document_id` is made per page in `ingestion.py`.
2. **Adding the same file twice stores it twice** (118, then 236 chunks). The id contains the path of the temporary file.
3. **One id per file is not enough alone.** `chunk_index` starts at 0 on every page and the chunk id is made of document id, index and the first 100 characters. Pages with the same header then get the same chunk id, and Chroma refuses the whole file ("Expected IDs to be unique"). Number the chunks through the whole file.
4. **After deleting everything, the keyword index still finds 5 chunks.** It is also empty after a restart and mixes collections. Rebuilding it takes 0.17 s for 5,000 chunks.
5. **`make dev` cuts uploads at 10 MB and then hangs.** `experimental.proxyClientMaxBodySize: "60mb"` in `next.config.ts` fixes it (50 and 55 MB arrived whole). It must be above 50, so that the API gives the "too large" answer.
6. The API's log contains every address with its query, so the file name must stay in the `X-Filename` header.
7. The store folder is fixed in `ChromaVectorStore` (`data/embeddings/chroma`); `DATA_DIR` does not change it. For real runs, start the API or Streamlit from a small script outside the repo that gives `ChromaVectorStore` a temporary `persist_directory`. New lines in `data/security_audit.log` from these runs are fine.

## Design

**One file, one document** (`src/rag/ingestion.py`, `pipeline.ingest()`)
- All pages of a file share one `document_id`, made from the file's content only, not its path or name.
- `chunk_index` runs through the whole file.
- Adding a file first replaces chunks already stored under the same id. Make the new embeddings before deleting the old chunks, so a failure loses nothing.
- Documents stored before this change stay as they are; they can still be listed and deleted.

**Keyword index**
- It follows the vector store instead of being filled by `ingest()`. Before a hybrid search, rebuild it from the current collection if that collection changed since the last build: another collection, a restart, or any add or delete, including those Streamlit makes directly on the store.
- When hybrid search is off (the default), do no work for it.
- Put the code in `bm25_retriever.py` or `vectorstore.py`, and call it the same way from `query()` and `query_stream()`.

**API** (new module `api/documents.py`; endpoints and replies as in `docs/web_api.md`)
- Order for an upload: claim the job lock (409 at once if busy), check name and type, write the body to a temporary file while counting, then work in a thread.
- Preview uses `DocumentLoader` and `assess_pdf_quality`, and stores nothing.
- The temporary file is always deleted: after success, an error, a file that is too large, and a disconnect.
- **The lock is released by the thread that does the work, not by the request.** If the request is cancelled, `asyncio.to_thread` keeps running; releasing earlier would let a question start in the middle of an ingest.
- Clean the name: drop folders and control characters, at most 255 characters. Errors and logs of the API never contain it, nor any path.
- List and delete must work when Ollama is off. Open the vector store separately from the pipeline in `services.py`, once, and let the pipeline use the same one.
- An unknown document id gives 404. Zero chunks gives 422 `extraction_failed`.
- A plain text file above 500,000 characters is refused by safety layer 1. For uploads, the `blocked_content` message also mentions this limit.
- `GET /api/settings` also returns `upload_mb` and `upload_types`.

## Acceptance Criteria

Write tests first. API tests use fakes; store tests use a temporary Chroma folder and fake embeddings.

- [x] A PDF with several pages that share the same long header is one entry in `list_documents()` with all its chunks, and each chunk keeps its page number
- [x] Adding the same content twice, also under another name, leaves one document and the same number of chunks. If making embeddings fails, the old copy is still there
- [x] Hybrid search finds a document after it is added and after a restart (new pipeline on the same folder); it does not find it after a delete, also when deleted directly on the store, or from another collection. Tested for `query()` and `query_stream()`
- [x] With hybrid search off, no keyword index is built
- [x] Every status and code for uploads in `docs/web_api.md` has a test: 409, 413, 415, 422 (`invalid_request`, `blocked_content`, `extraction_failed`), 503. No reply or API log line contains a path or the file name
- [x] A test proves the temporary file is gone after success, an error, a file that is too large and a disconnect
- [x] A test proves that a cancelled upload keeps the lock until its work has ended, and that the lock is always free afterwards
- [x] Listing and deleting work while the language model is unavailable
- [x] `next-config.test.ts` checks the new limit
- [x] Real run on port 8416 with a temporary store: preview, add, list and delete the sample judgment (`data/samples/`, read only) with `curl`; a question about it is answered with sources before the delete and refused after. Results in `notes.md`
- [x] Streamlit still adds, lists and deletes a document (real run with a temporary store)
- [x] `make check` and `pnpm e2e` exit 0

## Plan

1. Document ids and chunk numbers, with replacing.
2. Keyword index from the store.
3. `services.py`: the store without the language model.
4. `api/documents.py`, errors, settings, `next.config.ts`.
5. Real runs. Update `AGENTS.md` (`python-multipart` is not used) and `docs/architecture.md`; in `docs/web_api.md`, remove "planned" for these endpoints and the "Known bug" paragraph.

If something does not work as described here, stop and write it in `handoff.md` instead of changing the design.

## Status

`done`

## Outcome

The API can preview, add, list and delete documents. One file is one document, the same content replaces its earlier copy, and hybrid search follows the store. The review also made long documents (more than 5,461 chunks) work and fixed a case that could block the app until a restart.
