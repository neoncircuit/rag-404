# Handoff — p5-api-documents

Role: Coder. No commit made.

## What changed

| File | Change |
| --- | --- |
| `apps/backend-py/src/rag/ingestion.py` | One content-based MD5 `document_id` per file (`_content_document_id`) shared by all PDF pages and text/markdown/docx docs. Loader log lines no longer include file paths/names. |
| `apps/backend-py/src/rag/chunker.py` | `renumber_chunks(chunks, start_index=0)` renumbers `chunk_index` across a whole file (fresh chunk ids). |
| `apps/backend-py/src/rag/pipeline.py` | Renumbers chunks across pages; generates embeddings first, then deletes chunks for the new document ids and calls `add_documents()` (replace-on-ingest). Removed `BM25Retriever.add_documents()` from ingest; `BM25Retriever(self._vectorstore)`. Ingest log line drops the path. File is 776 lines. |
| `apps/backend-py/src/rag/vectorstore.py` | `_revision`, `keyword_index_version` `(collection, revision)`, bumps on add/delete/switch/delete_collection/delete_documents, and `get_index_chunks()` reads stored chunks/metadata. |
| `apps/backend-py/src/rag/bm25_retriever.py` | Optional store reference; `_sync_with_store()` lazily rebuilds from `get_index_chunks()` in `retrieve()` only when version changed. Hybrid off does no index work. |
| `apps/backend-py/api/services.py` | `get_store()` opens one `ChromaVectorStore` without loading models; `get_pipeline()` builds around the same store (`_build_pipeline(store)`). |
| `apps/backend-py/api/errors.py` | Maps `DocumentIngestionError` to 422 `extraction_failed`; upload blocked message adds the 500,000-character plain-text limit; logs only exception type/layer for blocked, ingestion, LLM and unexpected upload errors (no paths/names). Upload flag on `describe_error`/`error_response`. |
| `apps/backend-py/api/schemas.py` | `UPLOAD_TYPES = (".pdf", ".txt", ".md", ".docx")`; `describe_settings(upload_mb)` returns `limits.upload_mb` and `limits.upload_types`. |
| `apps/backend-py/api/routes.py` | `create_router(services, lock, web)` passes `web.max_upload_mb` to settings. |
| `apps/backend-py/api/main.py` | Creates one shared `JobLock`, includes `create_router` and `create_documents_router`. |
| `apps/backend-py/api/uploads.py` | New: filename cleaning (percent-decode UTF-8 strictly, reject bad `%`/invalid UTF-8, drop folders/control chars, max 255 preserving suffix), suffix check, temp-file streaming with byte limit, preview extraction via `DocumentLoader`/`assess_pdf_quality`, safe temp deletion. |
| `apps/backend-py/api/documents.py` | New: `GET /api/documents`, `POST /api/documents/preview`, `POST /api/documents`, `DELETE /api/documents/{document_id}`; shared lock, 409 busy immediate, 415/413/422/503/404/500 mapping, worker-thread cleanup and lock release; cleanup still runs when the request is cancelled. |
| `apps/frontend-ts/next.config.ts` | Dev proxy adds `proxyClientMaxBodySize: "60mb"`. |
| `apps/backend-py/tests/api_fakes.py`, `tests/conftest.py` | Fake pipeline ingest/store/services and shared `temp_paths` fixture recording created temp files. |
| `apps/backend-py/tests/test_pipeline.py`, `test_ingestion.py`, `test_api_services.py`, `test_api_requests.py` | New store/document-id/keyword-index/services/settings tests. |
| `apps/backend-py/tests/test_api_documents.py`, `test_api_uploads.py`, `test_api_documents_cancel.py` | New API tests: preview, upload name/size/type/blocked/extraction/errors/leaks, busy 409, list/delete without model, 404, cancelled upload lock ownership and temp cleanup. |
| `apps/frontend-ts/tests/next-config.test.ts` | Asserts `proxyClientMaxBodySize === "60mb"`. |
| `AGENTS.md` | Web API runtime line removes `python-multipart` (raw body + `X-Filename` instead). |
| `docs/architecture.md` | Overview/component/data-flow updates plus a Web API section (store lazy open, upload temp flow/lock, keyword index following store). |
| `docs/web_api.md` | Documents endpoints no longer "planned"; removed the known BM25 bug paragraph; noted the 60 MB proxy body limit. (Planner's earlier edits in this file and `tasks/current_sprint.md` left intact.) |

Untouched: `apps/backend-py/requirements.txt`, `data/` (except runtime logs outside task control), `models/`, task page/UI code, dependencies, `tasks/current_sprint.md` (pre-existing edits left as-is). No commit.

## How to verify

Run from repo root:

```bash
make check
```

Result on final code: exit 0 — ruff format/lint clean; Python `699 passed, 14 deselected, 1 warning`; frontend lint, typecheck, `139 passed`, static build succeeded.

```bash
cd apps/frontend-ts && PYTHON="$PWD/../backend-py/.venv/bin/python" pnpm e2e
```

Result on final build: exit 0 — `6 passed (16.8s)`.

Targeted API/document tests:

```bash
cd apps/backend-py && .venv/bin/python -m pytest tests/test_api_documents.py tests/test_api_uploads.py tests/test_api_documents_cancel.py tests/test_pipeline.py tests/test_ingestion.py tests/test_api_services.py tests/test_api_requests.py -q
```

Real runs (temporary stores, port 8416; details in `notes.md`):

- API: preview sample judgment → 33556 chars, 12 pages, quality ok; add → 118 chunks; second add under another name keeps one document/118 chunks; chat before delete answers with 5 sources and page citations; delete 204, repeat 404, list `[]`, status chunks 0; chat after delete returns empty sources and `low_confidence` refusal. Logs contain no upload filename or temp path.
- Streamlit `AppTest` with temporary store: uploaded/ingested a txt file (1 chunk), listed it in sidebar (`1 document(s), 1 chunks`), clicked its delete button (`X`) → document list empty. Logs clean.
- No leftover listeners on 8404/8405/8416/8501; only started PIDs were stopped. `make check` log: `/tmp/opencode/p5-api-documents-make-check.log`.

Repository checks:

```bash
git diff --stat && git status --short
```

`src/rag/pipeline.py` is 776 lines (HEAD had 777). New API modules: `api/documents.py` 182 lines, `api/uploads.py` 150 lines.

## Acceptance criteria

- [x] Multi-page PDF with repeated header is one listed document with all chunks and page numbers — `test_pipeline.py::test_multi_page_pdf_is_one_document_and_keeps_page_numbers`; real sample listed one document with 118 chunks across 12 pages.
- [x] Same content twice (also different name) leaves one document/chunk count; failed embeddings keep old copy — `test_same_content_twice_under_another_name_replaces_the_copy`, `test_failed_embedding_keeps_the_old_copy`; real run add-twice kept 118 chunks.
- [x] Hybrid search follows add/restart/direct store delete/collection isolation for `query()` and `query_stream()` — `test_hybrid_search_builds_bm25_from_the_store`, `test_hybrid_search_follows_add_restart_and_delete[query|query_stream]`, `test_hybrid_search_does_not_mix_collections`; real run answered before delete and refused after.
- [x] Hybrid off builds no keyword index — `test_hybrid_off_builds_no_keyword_index`.
- [x] Upload statuses/codes tested: 409, 413, 415, 422 (`invalid_request`, `blocked_content`, `extraction_failed`), 503; no reply/API log contains path or name — `test_api_uploads.py`, `test_api_documents.py`, `test_api_documents_cancel.py`.
- [x] Temp file removed after success, error, too large, disconnect/cancel; cancelled upload keeps lock until worker ends and lock is free afterwards — `temp_paths` assertions across test files, `test_api_documents_cancel.py`.
- [x] Listing/deleting work while model unavailable — `test_list_and_delete_work_without_the_language_model`, `test_store_opens_once_without_loading_models`, `test_pipeline_uses_the_store_opened_for_documents`.
- [x] `next-config.test.ts` checks the new proxy body limit — passed.
- [x] Real port 8416 temporary-store API run and results in `notes.md` — completed, logs clean.
- [x] Streamlit adds/lists/deletes with temporary store — `AppTest` real run completed, logs clean.
- [x] `make check` and `pnpm e2e` exit 0 — verified on final code.

## Not run / residual risk

- Python integration tests (`pytest tests/ -m integration`) not run; no integration markers changed, and real API/Streamlit runs cover ingest/query with live Ollama.
- Docker Compose / `./run.sh`, `make dev` live browser proxy not run for this task; 60 MB proxy limit verified by `next-config.test.ts` only, not a real >10 MB upload through Next dev server.
- Streamlit verification used `AppTest` (real script/state/pipeline/store/embeddings, not a browser-rendered UI screenshot). No page UI code changed.
- API log files record the configured Chroma store directory at startup; upload filenames and upload/source temp paths are absent. Loader/pipeline logging changes also affect Streamlit/CLI logs (counts only now).
- `data/security_audit.log` may have new runtime lines from real runs, as allowed by task.md.

## Deviations / notes

- None to the design. Small extra hardening beyond the listed touch points: wrapped `_accept_upload` and document store reads/errors so unexpected failures return contract 500 JSON and log only the exception type (no path/name); added loader/pipeline log-line cleanup to meet the no-path log requirement.
- Nothing in `task.md` was found not to work as described.

## Open questions

- None.
