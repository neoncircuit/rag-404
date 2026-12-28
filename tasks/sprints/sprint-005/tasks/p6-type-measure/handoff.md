# Handoff: Measure answers with and without the filter by type

- New: `data/eval/document_type_questions.jsonl` (32 questions, `verified_by` empty).
- `scripts/eval_mixups.py` has `--set types` and `--filter`; `src/eval/mixup_eval.py` also counts whether the right document was found.
- No change to the app: no type is chosen by default, as before.
- Check: `make check`; measurement: see `docs/evaluation.md`.

Not run: llama.cpp, Docker for real, browser tests (the page did not change).
