# Sprint `sprint-008` Retrospective

> Written by Claude. James asked to close the sprint on 2027-01-02.

**Dates:** 2027-01-01 → 2027-01-02
**Goal:** Someone who opens the project on GitHub sees the app at work, and a full recorded run stands in if the live demo fails.
**Outcome:** `partially-completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p3-readme-recording | done | An 83-second clip near the top of the README |
| p3-visible-llm | done | The page names the AI model on the button, while it writes, and above every answer |
| p3-backup-recording | carried over | Only James can rehearse and record it |

How the goal was met:

| Part of the goal | Met? | Evidence |
| --- | --- | --- |
| Visitors see the app at work | yes | The project page has the player, and the video loads without signing in |
| A recorded run as a fallback | no | `docs/demo_script.md` still says "not made yet" |

## What Went Well

- James looked at the first clip and noticed that nothing says an LLM answers. That led to a real fault: the page said "Searching your documents…" while the model was already at work.
- The uploaded video was compared with the recording, and the public page was checked as a visitor.

## What Could Be Improved

- The backup recording was carried over for the third time, again without a date.
- The clip was recorded twice, because the page changed after the first take. Record after the page is settled.
- Both finished tasks were built and reviewed in one session. Nobody independent has checked them.

## Lessons Learned

- A status that comes with the result comes too late → distilled to `docs/lessons.md`

## Velocity

- Planned: 2 tasks
- Completed: 2 tasks, one of them added during the sprint
- Completion: 50% of the plan, 67% with the added task
- Carried over to: no sprint yet, see `tasks/todo.md` (`p3-backup-recording`)

## Scope Changes

- Added: `p3-visible-llm`, at James' wish after watching the clip.
- Not tested: a summary and llama.cpp with the new wording in the real app; the clip was not watched in a browser on GitHub.
