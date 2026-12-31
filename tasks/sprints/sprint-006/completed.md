# Sprint `sprint-006` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-29 | p2-named-documents | A question that names a stored court case is answered from that judgment only; off by default | Right answers on 19 new questions 13 instead of 9 (basic) and 15 instead of 12 (full), measured in MLflow; `make check` exits 0 (1293 and 256 passed); PASS, built and reviewed in the same session |
| 2026-12-29 | p3-token-metrics | Tokens read and written, speed, time and context use under each answer, with a warning when text did not fit | Tried on the real model, also with a chat that was cut; `make check` exits 0 (1314 and 268 passed), 24 browser tests; llama.cpp only with fakes; PASS, built and reviewed in the same session |
| 2026-12-29 | p2-long-chats | Only the newest messages that fit are sent to the model, with a note when older ones were left out | Four chats with 61 questions on the real model, none cut; `make check` exits 0 (1324 and 268 passed); llama.cpp only with fakes; PASS, built and reviewed in the same session |
| 2026-12-30 | p3-edit-question | A question can be edited in its place and asked again, and every chat in the list has its own delete button | Tried with the real model at 1366 and 390 pixels; `make check` exits 0 (1324 and 276 passed), 25 browser tests; PASS, built and reviewed in the same session |
| 2026-12-30 | p3-read-aloud | A button that speaks an answer with a local English voice; online voices of the browser are never used | Heard by James on Windows; `make check` exits 0 (1324 and 287 passed), 26 browser tests with a stand-in for speech; PASS, built and reviewed in the same session |
| 2026-12-30 | p3-summary-offer | A chat question that asks for a summary of a whole document gets an offer to start it, instead of an answer from five passages | Tried on the real app; `make check` exits 0 (1324 and 324 passed), 27 browser tests; the summaries themselves still get names and dates wrong; PASS, built and reviewed in the same session |
| 2026-12-30 | p3-copy-answer | A button that copies an answer with its sources, and with the safety warning if there is one | Tried on the real app in Chromium; same checks; PASS, built and reviewed in the same session |
| 2026-12-31 | p2-document-overview | Questions about who, what and when are answered with an overview that the local model writes once per document; switched on by James | Measured (`docs/evaluation.md`), 25 of 25 first questions right in a real `make demo`; `make check` exit 0; PASS, built and reviewed in the same session |
| 2027-01-01 | p3-model-menu | The model is chosen beside the question in Chat and Compare, and every finished answer and summary names the model that wrote it | `make check` exit 0, 27 browser tests, three models switched in one real chat; Compare with another model not run on the real app; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

All four are carried over, see "Left over from Sprint 006" in `tasks/todo.md`.

- `p3-readme-recording`: the video is made and waits for James to upload it
- `p3-backup-recording`: James has not rehearsed and recorded it yet
- `p4-deck`: not started, the length is not decided
- `p2-better-summaries`: built and off by default; not measured since the prompts changed, not reviewed
