# Handoff

## What changed

- `src/rag/document_overview.py` (new): the model writes an overview when a document is added; stored with the first passage; added as the last source of an answer if passages were found.
- The outcome is kept only as a word-for-word quote (`is_quote`).
- `pipeline.py`: one call in `ingest()`, the same call in `query()` and `query_stream()`. 662 lines, 665 before (a doubled branch was removed).
- `summary_sections.start_and_end()` moved out of `summary_facts.py`, unchanged for summaries.
- API: `region` can be `"overview"`, with its whole text. Page: "overview written by the AI", "Not a quote. Check it against the document.", also when copied.
- `scripts/eval_overviews.py`, `src/eval/overview_eval.py`, `data/eval/overview_questions.jsonl` (114 questions).
- Setting `advanced_rag.document_overview`, on since 2026-12-31 by James' decision. No new dependency.
- Tests about something else run without it (`tests/conftest.py`); marker `shipped_overview` runs a test with the shipped setting.

## Decisions

- "Who wrote this article?" stays refused: it finds no passage, and rule 6 forbids an answer without evidence. The start of the document as evidence would be a change of that rule, so it is a question for James.
- Documents added before get an overview when the same file is added again.

## How to verify

```bash
make check
```

## Run on the real app (own store, port 8416)

- Interview question after a summary: Legal 10 of 10, Default 10 of 10; alone 10 of 10. Plaintiff, defendant, accusation after a summary: 5 of 5 each.
- `docs/demo_script.md`: questions 1 to 3 and the refusal 10 of 10 each; Compare question 5 of 5 with each setup.
- Adding the article: 18 s the first time, 1 s again (the overview is kept).
- Page looked at in Chromium; no other host asked.
- `make demo` with the switch on (2026-12-31): after a real summary 25 of 25 first questions right, script questions 12 of 12, Compare 4 of 4.

## Not run

- `full` measurement, several documents in one store, llama.cpp with a real model.
- The prompts file changed, so the paused summary measurement of `p2-better-summaries` starts again from the beginning.
