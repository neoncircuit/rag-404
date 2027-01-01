# Handoff

## Changed

- Measured on 6 documents, 3 summaries each, without and with the fact sheet. Results: `docs/evaluation.md`, Facts in Summaries. Every counted mistake: `notes.md`.
- `src/rag/summarizer.py` went from 257 to 139 lines. The steps with the model moved to `src/rag/summary_steps.py` (151 lines). Only names changed; one test line follows the new place of the sheet.
- The helper in `tests/test_summarizer.py` switches the sheet off itself, and a new test checks the setting of the project.
- `docs/architecture.md` and `AGENTS.md` name the new file.
- The switch `summaries.document_context.enabled` is `true` since James agreed on 2027-01-01. `docs/demo_questions.md` and `docs/lessons.md` follow.
- Tried in the real API with the switch on (own data folder, port 8416): the law article in 179 seconds, own case, year, court, judge and outcome right; the cited *Alcock* dated 1990 instead of 1991.

## Verify

```bash
make check
```

Run on 2027-01-01: exit 0, 1388 Python tests and 333 page tests. After the move, three summaries of the law article on the real model: run `2b431eb4b0d94db48a4abb12cfa0a115`.

## Not run

- llama.cpp, other models. The page itself was not opened; only its API was called.
- Nobody else has checked the count of false statements.

## Left open

- Sentences cut off in the middle, in 5 of 18 summaries with the sheet: partial summaries reach their length limit.
- A second conviction gets lost (*Constance Chee*, kidnapping).
