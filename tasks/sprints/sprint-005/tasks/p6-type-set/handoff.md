# Handoff: Labelled set of document types

- `data/eval/document_types.jsonl`: 36 labels. `data/eval/document_types/`: 26 made-up documents. 10 real ones are in `data/samples/`, not in git.
- `tests/test_document_type_set.py` checks the set. `docs/evaluation.md` says how to add a document.
- `make check` exits 0. On other computers and in CI the real documents are absent and that one test is skipped.
- Not run: any model on this set. That is `p6-type-suggest`.
