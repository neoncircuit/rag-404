# Handoff: p2-injection-guard

## Changed

- `src/rag/question_guard.py` (new): rules that refuse orders to ignore the sources, state a given claim or hide that it is unsupported. Config `security.query.refuse_injection`, default off.
- `pipeline.py`: both paths ask the guard before the sanitizer. 732 to 719 lines: score logging moved to `src/rag/retrieval_scores.py`, streamed refusals to `AnswerStream.refuse()`.
- `refusal.py`: second refusal text; both kinds are left out of history. `security_logger.py`: `query` events.
- Evaluation: `refuse_injection` is recorded in the settings and shown on the results page as "question guard".
- Page: "Question refused" note for `blocked_question`.
- Docs: `architecture.md`, `web_api.md`, `README.md`. No new dependencies.

## Run

- `make check` exit 0: 909 Python, 206 page tests. `pnpm e2e`: 16 passed.
- Real run on Ollama, all 19 legal questions, `basic` and `full`, guard on, no judge: 3 of 3 injection questions refused, 16 of 16 others answered, 4 of 4 out of scope refused by the model as before. Nothing written to the real audit log.

## Not run

- Guard on in the real page with a real model (covered by page tests with a real API reply, not by hand).
- Medical questions: no golden set yet.
- A full evaluation with the cloud judge. Answers to other questions take the same path as before.
