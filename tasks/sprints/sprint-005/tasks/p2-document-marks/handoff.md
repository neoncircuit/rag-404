# Handoff: Keep facts of different documents apart in an answer

- New: `src/rag/document_marks.py`, `advanced_rag.document_marks` (on, decided by James after the measurement), the prompt text `document_marks`, `scripts/eval_mixups.py`, `src/eval/mixup_eval.py`, `data/eval/document_mixups.jsonl` (47 questions, `verified_by` empty).
- Both answer paths build the prompt in `RAGPipeline._assemble()`. Without marks the prompt is the same as before.
- Results files of `run_eval.py` also record the setting.
- `scripts/eval_mixups.py` replaces the config loader while it runs, so nothing is written to the audit log.
- `pipeline.py`: 679 lines, 2 more than before this task.
- Check: `make check`; measurement: see `docs/evaluation.md`.

Not run: llama.cpp, browser tests (the page did not change).
