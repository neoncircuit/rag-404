# Task: Answer questions about who, what and when with an overview of the document

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

The questions a visitor asks first (who is the plaintiff, what is X's profession, when was it decided, who wrote it) are answered.

## Constraints & Context

- In an interview demo on 2026-12-30, "What is Lim Djoe Phing's profession?" got no answer. Page 1 says "the defendant, a neurosurgeon". The search found two weak passages, because the text there does not use the name.
- Idea: the model writes a fact sheet once, when a document is added (the one of `p2-better-summaries`, plus a line for each person with name, role and profession). It is stored with the document and given to the model beside the passages.
- It is text written by a model, so: the page shows it as "Overview, written by the AI" and never as a passage of the document; it is wrapped as untrusted; it is no evidence by itself, so without any passage the app still refuses (rule 6).
- "Who wrote this article?" finds no passage at all, so it stays refused under that rule. Decide in the build whether the start of the document may count as evidence for such questions.
- `query()` and `query_stream()` stay the same (rule 5). Off by default, tests for both states (rule 4). Both backends (rule 3). `pipeline.py` must not grow (rule 13).
- Documents that are already stored need a way to get an overview.

## Acceptance Criteria

- [x] A committed set of natural questions, at least 40, on at least four documents. Those on the law article are only for trying out.
- [x] Measured with and without, 3 runs, in MLflow. Questions that a document cannot answer are part of it and must still be refused.
- [x] The question of the interview is answered in 10 of 10 tries on the real app, also after a summary in the same chat.
- [x] All questions of `docs/demo_script.md` still behave as described.
- [x] The page shows what is written by the AI and what is from the document.
- [x] Time to add a document before and after is reported.
- [x] Tests, docs, `make check`.

## Status

`review`

## Outcome

Measured on fresh questions: 16 to 24 of 26 right, no question without an answer was answered. The interview question: 10 of 10 after a summary. James switched it on on 2026-12-31.
