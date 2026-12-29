# Current Sprint: `sprint-006`

**Sprint:** `sprint-006`
**Status:** `ACTIVE`
**Dates:** 2026-12-28 → not set
**Goal:** People can see the app at work without installing it, and James has a deck and a recording ready for interviews.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

In this order. A task has no folder until the planner creates it with `new-task.sh`; the planner then replaces its line here.

- [ ] `p3-readme-recording` — a silent clip of about 60 to 90 seconds with short captions, shown near the top of `README.md`: add a document, ask, open the source, a question it cannot answer, Compare. Recorded from the real app and model in a browser, on a temporary store. Done when it plays on the GitHub page, every step in it really happened, and shortened waiting is labelled. Check first how GitHub shows a video in a README and how large it may be; an upload through the GitHub page is done by James
- [ ] `p3-backup-recording` — James rehearses `docs/demo_script.md` once, timed and aloud, with Wi-Fi off in Windows for step 5, then records a full run as a fallback for the interview and for the CV. Afterwards remove "not made yet" from the script
- [ ] `p4-deck` — supports the live demo: problem · architecture · the 5→1 story · evaluation method · fix and results · security layers · trade-offs and non-goals · what is next. Length set by the interview format, not decided (5-minute walkthrough or 30-minute deep dive)
- [x] Search the document that the question names (`sprints/sprint-006/tasks/p2-named-documents/`)
- [x] Show how much the model reads and writes (`sprints/sprint-006/tasks/p3-token-metrics/`)
- [x] Keep long chats inside the context of the model (`sprints/sprint-006/tasks/p2-long-chats/`)
- [x] Edit a question and delete any chat from the list (`sprints/sprint-006/tasks/p3-edit-question/`)
- [x] Read an answer aloud with a voice of this computer (`sprints/sprint-006/tasks/p3-read-aloud/`)
- [x] Offer a summary of the whole document when a question asks for one (`sprints/sprint-006/tasks/p3-summary-offer/`)
- [x] Copy an answer with its sources (`sprints/sprint-006/tasks/p3-copy-answer/`)

## Constraints

Rules that apply to every task in this sprint.

- The recording for the README shows only made-up or public domain documents. The law article of the demo is copyrighted, so its text is not published.
- The recording shows no personal files, names, paths or keys.
- Every number on a slide or in a caption comes from a run in MLflow (AGENTS.md rule 7).
- The app does not change for the recording, except for faults found while recording.
- Large video files stay out of git.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-12-29: The app also gets token counts under each answer, although it was not to change in this sprint (James).
- 2026-12-28: A recording is also shown in the README, so that visitors see the app at work (James).
- 2026-12-27: James demonstrates live from their laptop. The recording is a fallback and for the CV.

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: fill in the task's `Outcome`, move the folder to
   `tasks/sprints/sprint-006/tasks/<task-slug>/`, tick the entry here, and log it in
   `tasks/sprints/sprint-006/completed.md`.
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
