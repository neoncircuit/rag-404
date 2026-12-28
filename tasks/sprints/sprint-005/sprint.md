# Sprint `sprint-005` Retrospective

> Written by Claude. James asked to close the sprint on 2026-12-28.

**Dates:** 2026-12-27 → 2026-12-28
**Goal:** The app suggests what kind of legal or medical document each upload is, James can correct it, and a measurement shows whether limiting a question to chosen kinds gives better answers.
**Outcome:** `completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p5-web-chats | done | The page is a chat dashboard with several chats |
| p2-sentence-cuts | dropped | Built and measured, then taken out: it repaired some answers and broke others |
| p6-type-set | done | 44 labelled documents in the end, 10 of them real |
| p6-type-suggest | done | Suggestion by the local model, off by default; the type menu is always there |
| p6-type-articles | done | 30 of 30 types right, before 28 |
| p2-retrieve-refactor | done | One search step for both answer paths; same answers before and after |
| p6-type-filter | done | A question can be limited to chosen types |
| p2-document-marks | done | Mixed-up answers from 12 to 0 of 99 (`basic`) and 16 to 3 of 99 (`full`) |
| p6-type-measure | done | The filter finds the right document more often, but hides answers in other types |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| Suggests the type | yes, off by default | `docs/evaluation.md`, Labelled Document Types |
| James can correct it | yes | Type menu; a correction survives adding the file again |
| A measurement of the filter | yes | `docs/evaluation.md`, Filter by Document Type. It helps when the right type is chosen, so none is chosen by default |

## What Went Well

- Real court judgments from James showed two faults that the first test article could not show: text cut in the middle, and facts of two cases mixed up.
- A change that did not help was taken out after it was measured.
- Five questions were written against the filter. They decided the default.

## What Could Be Improved

- Every task was planned, built and reviewed in one session, and the same session wrote most questions and counted the mix-ups. Nobody independent has checked them.
- Most documents in the tests are short and made up.
- The measuring runs stopped when a session ended. Each run saves its result only at the end.

## Lessons Learned

- Give the model the information that a rule needs → distilled to `docs/lessons.md` (Web App)
- Measure what a filter hides, not only what it finds → distilled to `docs/lessons.md` (Web App)
- The order of a list in a prompt changes the answer → distilled to `docs/lessons.md` (Web App)
- Cutting at sentence ends did not help → distilled to `docs/lessons.md`

## Velocity

- Planned: 5 tasks when the sprint opened
- Completed: 8 tasks, three of them added during the sprint
- Completion: 8 of 9 listed tasks (89%), one dropped
- Carried over to: none

## Scope Changes

- Added by James: `p5-web-chats`, `p2-sentence-cuts`, `p6-type-articles`, `p2-document-marks`.
- Not tested: llama.cpp and Docker for real with types, filter and marks.
- Known and not fixed: one question is still mixed up in `full`; an answer that fails because of the filter does not say so; the model often misses a fact in a passage that it was given.
