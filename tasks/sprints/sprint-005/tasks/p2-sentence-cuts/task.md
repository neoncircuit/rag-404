# Task: Cut text at sentence ends in the full setup

**Sprint:** `sprint-005`
**Created:** 2026-12-27

## Goal

The `recursive` rule, used by `full`, cuts at sentence ends, as README and its docstring already say, and a measurement shows whether answers get better.

## Constraints & Context

- Found on 2026-12-27: PDF text has a line break at the end of every printed line, and the rule tried line breaks before sentences. In a trial on two judgments and the article, 497 of 575 parts began in the middle of a sentence. One cut fell between "certified the cause of death as" and the cause, and the answer came out without it.
- A repair of documented behaviour, so no new switch. It changes `full`, whose numbers are in `docs/lessons.md`, so it stays only if it does not make answers worse.
- `basic` (`sentences`) does not change. Own `separators` keep working as they are.
- No new dependency. `chunker.py` (604 lines) should not grow by more than needed.
- Measured with the local judge. The cloud judge only runs if James agrees.

## Acceptance Criteria

- [ ] A test with text broken into lines like a PDF shows every part starting at a sentence start, and no part over `chunk_size` plus the overlap
- [ ] A sentence longer than `chunk_size` is still cut, at line ends or spaces
- [ ] The 23 questions of the trial, three runs each, before and after: the deciding passage is found at least as often, and no fewer answers are right
- [ ] Three logged runs of the legal set before and after with the same judge: page measures and scores are not clearly worse
- [ ] README, `docs/lessons.md` and the config comment match the code
- [ ] `make check` exits 0

## Plan

1. Measure before. 2. Failing tests. 3. Change the order of cuts and the overlap. 4. Measure after. 5. Docs.

## Status

`dropped`

## Outcome

Built, measured and taken out again on James' decision. It repaired some answers and broke others, two of them about the demo article, so the criteria for the two measurements were not met. The finding is in `docs/lessons.md`. No code changed.
