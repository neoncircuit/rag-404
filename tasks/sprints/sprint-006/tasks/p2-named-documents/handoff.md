# Handoff: Search the document that the question names

- New: `src/rag/document_names.py`, switch `advanced_rag.named_documents.enabled` (off).
- `src/rag/passage_search.py` limits the search for both answer paths; `src/rag/document_marks.py` also marks passages of one named case.
- New: `data/eval/document_name_questions.jsonl` (62 questions, `verified_by` empty); `scripts/eval_mixups.py` has `--set names`, `--named` and `--use confirm`.
- Check: `make check`; measurement: see `docs/evaluation.md`.

Not run: llama.cpp, Docker for real, browser tests (the page did not change), the live demo with the switch on. The older question sets were measured before the last fix.
