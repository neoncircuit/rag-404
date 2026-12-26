# Sprint `sprint-004` Retrospective

> Written by Claude. James asked to close the sprint on 2026-12-27.

**Dates:** 2026-12-25 → 2026-12-27
**Goal:** One command makes the app ready for a demo of about 5 minutes that never depends on luck.
**Outcome:** `partially-completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p3-prepare-demo | done | `./run.sh --demo` prepares everything and says "Demo ready" |
| p3-demo-script | done | Five steps with questions that were tried many times on the real model |
| p2-source-name | done | Answers can no longer show a file path |
| p3-compare-mode | done | `basic` and `full` answer side by side while the demo collection is open |
| p3-guard-switch | done | One click shows an order obeyed, then refused |
| p3-backup-recording | carried over | Only James can record it |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| One command | yes | The whole script was walked through in Chromium on 2026-12-27 after `./run.sh --demo`, on a temporary store, as described in every step |
| About 5 minutes | not known | The script adds up to about 6 minutes. Nobody has timed it aloud |
| Never depends on luck | partly | Every question behaved as described each time it was counted. There is no recording yet, and Wi-Fi was not switched off in Windows |

## What Went Well

- Counting repeated answers, not trying a question once, removed three questions that would have failed in front of an audience.
- Each new view and switch was tried on the real model before it went into the script.
- Trials ran on a temporary store, so James' documents and audit log stayed as they were.

## What Could Be Improved

- Every task was planned, built and reviewed in one session. Nobody independent has read the code.
- The script grew with every feature. A sixth minute was added without a rehearsal.
- CI was twice reported as passed when it had failed. Its result is now read before it is reported.

## Lessons Learned

- Try an attack with the protection off before showing the protection → distilled to `docs/lessons.md` (Security Hardening)
- Tests of waiting need their own clock → distilled to `docs/lessons.md` (Web App)
- The model repeats whatever is in its prompt → distilled to `docs/lessons.md` (Web App)

## Velocity

- Planned: 4 tasks when the sprint opened
- Completed: 5 tasks, two of them added during the sprint
- Completion: 5 of 6 listed tasks (83%)
- Carried over to: `sprint-005` (`p3-backup-recording`, in `tasks/todo.md` until it opens)

## Scope Changes

- Added by James: `p2-source-name`, `p3-guard-switch`.
- Planned for later, not started: document types for legal and medical (`p6-*` in `tasks/todo.md`).
- Not tested: llama.cpp and Docker for real with Compare and the switch, a timed rehearsal.
