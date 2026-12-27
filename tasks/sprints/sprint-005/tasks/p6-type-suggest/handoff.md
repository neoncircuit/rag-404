# Handoff: Suggest and correct document types

## What changed

- `src/rag/document_types.py` (suggest, keep, correct), `document_types` in `model_config.yaml`, prompt in `prompt_templates.yaml`. Off by default.
- `vectorstore.py`: read and update the metadata of one document. `pipeline.py` has the same number of lines as before.
- `PUT /api/documents/{id}/type`; type in `GET /api/documents`; list of types in `GET /api/settings`.
- Page: type menu with "Save type" for each stored document, and a note that a type restricts nothing. The menu is there also with the suggestion off.
- `scripts/eval_document_types.py` and `src/eval/document_type_eval.py` measure it. No new dependency.

## Result

24 of 26 right in each of three runs, 9 of 10 real ones. MLflow `e25f4b51fecc4fef8394d9e1d41d4fc2`. Both articles were wrong (called judgments).

## How to check

- `make check`; `pnpm build` and `pnpm e2e` in `apps/frontend-ts/`.
- Set `document_types.suggest: true`, start the app, add a file.

## Not run

- llama.cpp: no model file on this computer. The code uses only `LocalLLMBase.generate()`.
- Docker, Windows, a real phone.
