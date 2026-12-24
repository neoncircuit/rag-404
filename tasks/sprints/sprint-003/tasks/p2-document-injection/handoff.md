# Handoff: p2-document-injection

## Changed

- `src/rag/document_guard.py` (new): replaces sentences that give orders to an AI with `[instruction to an AI removed]`. Config `security.retrieval.remove_instructions`, default off. Runs first in layer 2, so questions, streamed questions and summaries are covered, also for documents that are already stored.
- The answer carries a note, which the page already shows ("Note: ..."). It does not fail the safety check.
- `sandwich_instructions` now works, for questions. It was `true` in the config without any effect; it is `false` now, so nothing changes for users. Removed `ContextAssembler.assemble_prompt()` and `max_context_chars`: nothing used them.
- Evaluation results record all three injection switches, and the results page names them.
- `tests/fixtures/document_attacks.json`: eight known and eight unseen attacks.
- Docs: `architecture.md`, `web_api.md`, `lessons.md`, `README.md`. No new dependencies.

## Run

- `make check` exit 0: 960 Python, 206 page tests. `pnpm e2e`: 16 passed.
- Real run on Ollama, four setups, 136 answers: see `notes.md`.
- Nothing is removed from the sample article or the fixture documents.

## Not run

- `full` setup, summaries and medical documents with a real model. Tests with a fake model cover the summary path.
- The legal baseline with the switches on.
- A sentence cut in two by a chunk border may be missed.
- The page does not warn at upload, only under an answer.
