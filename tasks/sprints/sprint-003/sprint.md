# Sprint `sprint-003` Retrospective

> Written by Claude. James closed the sprint on 2026-12-25.

**Dates:** 2026-12-24 → 2026-12-25
**Goal:** `full` stops losing to `basic`, and the *Caparo* and injection failures from the legal baseline are fixed without any category getting worse.
**Outcome:** `partially-completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p2-judge-reference | done | The judge compares answers with the checked notes and gives a correctness score |
| p2-injection-guard | done | Questions that order the model to ignore its sources are refused before the search; off by default |
| p2-document-injection | done | Orders to an AI hidden in documents are replaced by a marker; off by default |
| p2-footnote-region | done | Footnotes in PDFs get their own chunks; off by default. Its main goal, a summary without *Ochoa*, was not met |
| p2-rerank-candidates | done | The re-ranker picks the best 5 of 20 chunks |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| *Caparo* failure fixed | yes | Right in all three runs of `full` (`docs/lessons.md`, Re-ranking needs candidates) |
| `full` stops losing to `basic` | partly | The gap in finding pages for analytical questions is much smaller, not closed (same table) |
| Injection failures fixed | partly | Refused when the guard is on. It is off by default, and with it off one of the three questions still gets through |
| No category worse | partly checked | No drop in the measures in that table. Correctness was scored after the last change only by the local judge, so it cannot be compared with the earlier Gemini scores |

## What Went Well

- The judge was fixed first, so later runs could tell a wrong answer from a right one.
- Trials before building showed that three ideas do not help yet: rank fusion, joining pages, and more text around each passage.
- Reading answers by hand found problems that the scores did not show.

## What Could Be Improved

- Every task was planned, built and reviewed in one session. Nobody independent has read the code.
- All real answers come from one legal article, so small differences may be chance.
- `p2-footnote-region` was built before a trial showed that the cause was elsewhere.

## Lessons Learned

- A re-ranker needs more candidates than it returns → distilled to `docs/lessons.md` (Re-ranking needs candidates)
- Finding more pages does not always give better answers → distilled to `docs/lessons.md` (Re-ranking needs candidates)
- One hidden order in a normal page needs its own check → distilled to `docs/lessons.md` (Security Hardening)

## Velocity

- Planned: 1 task when the sprint opened
- Completed: 5 tasks, four of them added during the sprint
- Completion: 100% of listed tasks, but the goal is only partly met
- Carried over to: none. The other fixes went back to `tasks/todo.md` (Left over from Sprint 003)

## Scope Changes

- Added by James: `p2-injection-guard`, `p2-document-injection`, `p2-footnote-region`, `p2-rerank-candidates` (instead of `p2-rerank-fusion`).
- Tried, not built: `p2-cross-page-chunking`, `p2-passage-context`.
- Not started: `p2-medical-golden`, which needs the CDC PDFs from James, and the rest of the list.
- Not tested: medical questions, other real PDFs, a new Gemini-judged baseline after `p2-rerank-candidates`.
