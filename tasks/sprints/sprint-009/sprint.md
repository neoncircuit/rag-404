# Sprint `sprint-009` Retrospective

> Written by Claude. James asked to close the sprint on 2027-01-03.

**Dates:** 2027-01-02 → 2027-01-03
**Goal:** The model is never given a made-up case citation or year of decision together with a question or a summary.
**Outcome:** `completed`, with the limits below

## Results

| Task | Status | Note |
| --- | --- | --- |
| p2-overview-citation | done | A line whose citation or year of decision is not in the document is left out before the model sees it |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| No made-up citation | yes, if its year is in brackets | Real model, three judgments: all three made-up citations were left out |
| No made-up year of decision | partly | A year that is nowhere in the document is left out. A wrong year that stands there for another reason stays: one test judgment still gets the year of the suit |
| Nothing good is lost | yes | 44 of 58 right answers as before (MLflow `b5e46934b4ac4ee781c61cd28e1042b0`), and no line lost in 26 saved overviews |

## What Went Well

- One session built the fix and another reviewed it, unlike in Sprint 008. The review ran its own edge cases and the real model again.
- The check also corrects overviews that were stored earlier, so no document has to be added again.

## What Could Be Improved

- "Never" in the goal was more than the task could deliver. Write a goal that the acceptance criteria can prove.
- The measurement could not show the fix at work: none of its 6 documents gets a made-up citation. Only the three test judgments did.

## Lessons Learned

- An example in a prompt comes back as a fact → distilled to `docs/lessons.md`

## Velocity

- Planned: 1 task
- Completed: 1 task
- Completion: 100%
- Carried over to: none

## Scope Changes

- None.
- Not tested: a full summary of a long document with the real model after the change, the browser and integration tests, llama.cpp with a real model.
- Found, not fixed: a fact sheet made up the year of a document ("2023"). See `p2-document-year` in `tasks/todo.md`.
