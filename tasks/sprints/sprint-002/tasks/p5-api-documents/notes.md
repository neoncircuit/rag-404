# Scratchpad & Notes — p5-api-documents

## Observations

- `DocumentLoader` made a fresh id per page from the path; it now uses one `_content_document_id()` (MD5 of bytes) for every page/document of a file. Chunk ids stay unique by renumbering `chunk_index` across the whole file (`renumber_chunks`).
- `pipeline.ingest()` generates embeddings first, then calls `delete_by_document_id()` for the new ids and `add_documents()`. A failed embedding leaves the previous copy in place.
- The keyword index is now derived from the store: `ChromaVectorStore` keeps a revision and bumps it on add, delete, switch, delete collection and delete docs; `BM25Retriever` rebuilds lazily in `retrieve()` when `(collection, revision)` changed. With hybrid off, `get_index_chunks()` is never called and the index stays empty.
- `PipelineServices.get_store()` opens the shared `ChromaVectorStore` once without loading models; `get_pipeline()` builds the pipeline around that same store. List/delete therefore work with Ollama down.
- Upload handling: lock first, clean `X-Filename`, stream raw body to a named temp file while counting bytes, then work in a worker thread. The worker deletes the temp file and releases the lock in `finally`; the request thread only hands off ownership on success. Cancelling the request leaves the worker running and the lock held until it finishes.
- Preview uses `DocumentLoader` and `assess_pdf_quality` and stores nothing. Upload maps `DocumentIngestionError` and zero chunks to 422 `extraction_failed`; unknown delete ids to 404 `not_found`; blocked content on uploads includes the 500,000-character plain-text note.
- Log hygiene: `api/errors.py` logs only exception types/layer for blocked, ingestion and LLM errors, and only the exception type for unexpected upload errors. Loader/pipeline log lines were changed to counts without the path/name (`Loaded PDF (12 pages with text)`, `Loaded text (80 chars)`, `Ingested 1 docs, 1 chunks ...`).
- `next.config.ts` dev proxy limit is `"60mb"` so 50 MB uploads reach the API; `next-config.test.ts` asserts it.

## Measurements

- `make check` (final code): exit 0 — ruff format/lint clean; Python `699 passed, 14 deselected`; frontend `139 passed`; lint/typecheck/build clean.
- `PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e` (final build): exit 0 — `6 passed (16.8s)`.
- Python test additions: `tests/test_api_documents.py`, `tests/test_api_uploads.py`, `tests/test_api_documents_cancel.py` (cancel test uses `httpx.ASGITransport` + `asyncio` cancel), plus expanded `tests/test_api_services.py`, `tests/test_pipeline.py`, `tests/test_ingestion.py`, `tests/test_api_requests.py`.
- File sizes: `src/rag/pipeline.py` is 776 lines (was 777); `api/documents.py` 182 lines, `api/uploads.py` 150 lines.
- Store keyword-index rebuild measured by planner: 0.17 s for 5,000 chunks (no new measurement needed).

## Real run — API on port 8416 with temporary store

Store: `/tmp/opencode/chroma-8416-api-documents` (temporary, empty on start; `data/embeddings` untouched). API started by a script outside the repo with `ChromaVectorStore` redirected to that folder; Ollama default `qwen2.5:7b`, embedding `all-MiniLM-L6-v2`. Logs: `/tmp/opencode/rag-8416.log` and `/tmp/opencode/api8416-real2.log`. Sample `data/samples/1487-1994-sjls-jul-171.pdf` read only.

- Initial `GET /api/status`: `{"ready":true,"chunks":0,"busy":false,...}`.
- Preview `POST /api/documents/preview` with `X-Filename: 1487-1994-sjls-jul-171.pdf`:
  - `characters=33556`, `pages=12`, `quality={"status":"ok","message":"Good text density (2794 chars/page)."}`
  - `text` starts `Singapore Journal of Legal Studies\n[1994] 171 – 182\nNERVOUS SHOCK – EXTENDING TH...`
- Add `POST /api/documents` same file: `{"filename":"1487-1994-sjls-jul-171.pdf","chunks_created":118,"seconds":7.52}`.
- List `GET /api/documents`: `[{"document_id":"8f172e376eb5f0f4369fd424aa6a5262","filename":"1487-1994-sjls-jul-171.pdf","file_type":"pdf","chunk_count":118}]`; status `chunks=118`, `busy=false`.
- Add the same bytes again with `X-Filename: renamed-copy.pdf`: `{"filename":"renamed-copy.pdf","chunks_created":118,"seconds":0.83}`; list still has exactly one document (`renamed-copy.pdf`, `chunk_count=118`), status `chunks=118`.
- Chat before delete, question `What negligent act did the defendant commit during the operation on 6 June 1985?`:
  - `sources`: 5 entries; top 3 all `renamed-copy.pdf` pages 1, 4, 4 with scores 0.575, 0.524, 0.523.
  - Answer: `According to the document, the defendant performed the operation negligently on 6 June 1985. Specifically, the negligent act involved removing healthy tissue and causing a tear in the membrane covering the brain [1].`
  - `done`: `refusal=null`, `validation.passed=true`, `latency_ms=148940`.
- Delete `DELETE /api/documents/8f172e376eb5f0f4369fd424aa6a5262`: status 204, body 0 bytes. Repeat delete: 404 `not_found` (`Document not found.`). List: `[]`; status `chunks=0`, `busy=false`.
- Chat after delete: `sources: []`; refusal token (`I don't have enough confidence in the retrieved context...`); `done`: `refusal="low_confidence"`, `validation.passed=true`, `latency_ms=1703`.
- Log check: `grep -n "1487\|renamed-copy\|/tmp/tmp" /tmp/opencode/rag-8416.log /tmp/opencode/api8416-real2.log` → no matches. Access lines contain only `/api/documents/...` paths without filenames. (The only path logged is the configured Chroma store directory at startup.)
- All test processes stopped by PID; no listeners left on 8404/8405/8416/8501.

## Real run — Streamlit with temporary store

Store: `/tmp/opencode/chroma-8416-streamlit` (temporary, empty on start), driven through real Streamlit `AppTest` on `src/app/streamlit_app.py` (real `state.py`, `components.py`, `pipeline.ingest()`, real Ollama/embeddings; logs `/tmp/opencode/streamlit-8416.log`).

- Initial: title `RAG-404: Offline Document Q&A`, info `Chunks indexed: 0`.
- Uploaded `streamlit-temp-note.txt` (80 chars) via `file_uploader`; clicked `Ingest Documents`: success `Indexed 1 chunks from 1 files`, `store.list_documents()` → one document `streamlit-temp-note.txt`, `chunk_count=1`.
- Rerun render: sidebar caption `1 document(s), 1 chunks`, text `streamlit-temp-note.txt (1)`, info `Chunks indexed: 1`, one delete button `X`.
- Clicked `X`: `Deleted 1 chunks for document f41677f408a8ac807ba393f6b634c2ba`, doc list `[]`, sidebar caption `No documents indexed`.
- Log check: no `/tmp/tmp` or `streamlit-temp-note` in `/tmp/opencode/streamlit-8416.log`.

## Blockers / Questions

- None.

## References

- Task: `tasks/sprints/sprint-002/tasks/p5-api-documents/task.md`
- Contract: `docs/web_api.md`
- Temp-run scripts/logs outside repo: `/tmp/opencode/api_8416_temp_store.py`, `/tmp/opencode/streamlit_temp_store.py`, `/tmp/opencode/p5-api-documents-make-check.log`
- Final make-check log summary: Python `699 passed, 14 deselected`; frontend `139 passed`, build OK; e2e `6 passed`.
