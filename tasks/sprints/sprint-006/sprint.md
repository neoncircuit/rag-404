# Sprint `sprint-006` Retrospective

> Written by Claude. James asked to close the sprint on 2027-01-01.

**Dates:** 2026-12-28 → 2027-01-01
**Goal:** People can see the app at work without installing it, and James has a deck and a recording ready for interviews.
**Outcome:** `partially-completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p3-readme-recording | carried over | The video is made; James still has to upload it, then it goes into the README |
| p3-backup-recording | carried over | Only James can rehearse and record it |
| p4-deck | carried over | Not started; the length is not decided |
| p2-better-summaries | carried over | Built, off by default; the measurement and the review are missing |
| p2-named-documents | done | A question that names a stored court case is answered from that judgment |
| p3-token-metrics | done | Tokens, speed and context use under each answer |
| p2-long-chats | done | Only the messages that fit are sent to the model |
| p3-edit-question | done | Edit a question in its place, delete any chat |
| p3-read-aloud | done | A local voice reads an answer |
| p3-summary-offer | done | A question that asks for a summary leads to the summary |
| p3-copy-answer | done | Copies an answer with its sources |
| p2-document-overview | done | Who, what and when questions are answered; switched on |
| p3-model-menu | done | Model menu beside the question, model name under each answer |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| People see the app without installing it | no | The video exists, but is not in the README |
| A recording for interviews | no | `docs/demo_script.md` still says "not made yet" |
| A deck for interviews | no | `p4-deck` not started |
| The live demo itself (not in the goal) | improved | 25 of 25 first questions right in a real `make demo` (`tasks/p2-document-overview/`) |

## What Went Well

- Faults that James met in live use were turned into tasks at once. The biggest one, no answer to "who is the defendant", is fixed and was tried by James in the running app.
- Reading every stored overview found a made-up statement that no question had noticed.
- The measuring script now saves after every document, after two lost runs.

## What Could Be Improved

- None of the three tasks planned at the start is finished. Each waits for something only James can do or decide, and that was not asked for early enough.
- The scripted demo passed while natural questions failed. They were tried only after a demo had gone wrong.
- Every task was planned, built and reviewed in one session. Nobody independent has checked them.
- Summaries still get some names and years wrong.

## Lessons Learned

- A prompt that is too long loses the rules first → distilled to `docs/lessons.md` (Web App)
- A search for passages cannot summarise → distilled to `docs/lessons.md` (Web App)
- A long measurement must survive a restart → distilled to `docs/lessons.md` (Web App)
- A made-up fact needs a check in code, and a demo needs the questions people ask → distilled to `docs/lessons.md` (Web App)

## Velocity

- Planned: 3 tasks when the sprint opened
- Completed: 9 tasks, all of them added during the sprint
- Completion: 9 of 13 listed tasks (69%), 0 of the 3 planned ones
- Carried over to: the next sprint (`p3-readme-recording`, `p3-backup-recording`, `p4-deck`, `p2-better-summaries`, in `tasks/todo.md` until it opens)

## Scope Changes

- Added by James: all nine finished tasks and `p2-better-summaries`.
- Not tested: llama.cpp with a real model; Compare with another model on the real app.
- Known and not fixed: vague questions such as "Who wrote this article?" can be refused.
