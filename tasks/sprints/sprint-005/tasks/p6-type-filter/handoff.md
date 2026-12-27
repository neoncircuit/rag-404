# Handoff: Limit a question to chosen document types

- Search: `TypeFilter` in `src/rag/document_types.py`, used by `PassageSearch` for the vector and the keyword search. `BM25Retriever.retrieve()` takes `keep`.
- API: `settings.document_types` in `POST /api/chat`. The check of type names moved from the endpoint into `api/schemas.py` and is shared with `PUT /api/documents/{id}/type`, whose error text is now the general one.
- Page: `components/TypeFilter.tsx`, `lib/type-filter.ts`. Hidden if all documents have one type. A chosen type stays chosen if its documents are deleted.
- MLflow runs log `document_types` (`all` without a filter).
- `pipeline.py` grew from 670 to 677 lines, below the 726 it had before `p2-retrieve-refactor`.
- Check: `make check`, `pnpm build`, `pnpm e2e`.

Not run: llama.cpp, Docker, a real phone.

Outside this task: an answer mixed two judgments, with and without the filter (`notes.md`).
