# Task: Record a full demo run as a fallback

**Sprint:** `sprint-008`
**Created:** 2027-01-01

## Goal

If the live demo fails in an interview, James can play a full run of it instead.

## Constraints & Context

- James records it: it shows their own voice and pace. Slides in `docs/deck_notes.md`, steps in `docs/demo_script.md`.
- It shows the copyrighted law article, so it stays on the laptop: not in git, not on GitHub, not in the README.
- Wi-Fi is switched off in Windows for step 5. That was never tried before.

## Acceptance Criteria

- [ ] James has rehearsed slides and demo once, aloud and with a clock, and the times are in `notes.md`
- [ ] Step 5 worked with Wi-Fi off in Windows
- [ ] The recording shows all five steps and plays without a network
- [ ] `docs/demo_script.md` says where the recording is, and no longer "not made yet"

## Plan

1. `make demo`, wait for "Demo ready", and follow "Before the audience is there".
2. Rehearse once with a clock.
3. Record the screen with the microphone on.
4. Save it on the laptop, play it once with Wi-Fi off, and send the path for the script.

## Status

`carried-over`: waits for James
