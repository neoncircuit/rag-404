# Task: Read an answer aloud with a voice of this computer

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

A "Read aloud" button under each finished answer or summary speaks it, without any text leaving the computer.

## Constraints & Context

- James asked for text to speech (2026-12-30).
- The speech function of the browser, so no new dependency and no load on the graphics card. Some browser voices send the text to a server of their maker. Only voices that the browser marks as local (`localService`) are used (rule 1).
- English voices only, because the app and its evaluation are in English. Without one there is no button.
- An answer that failed the safety check is announced with the warning first, because a listener does not see it.
- Not part of this task: choosing a voice or speed, highlighting words, speaking a question.

## Acceptance Criteria

- [x] With only online voices, or none, there is no button (test).
- [x] The local English voice is used, also if its list arrives late (test).
- [x] Source marks such as [1] and formatting are not spoken. Years such as [1977] are (test).
- [x] Stop, another answer, another chat, another view and leaving the page end the speech (test).
- [x] A failed safety check is spoken first (test).
- [x] No request to another host (browser test). `make check`, build and browser tests pass. Docs updated.
- [x] James has heard it on Windows.

## Status

`done`

## Outcome

Built. James listened to it on 2026-12-30 and said that it sounds good.
