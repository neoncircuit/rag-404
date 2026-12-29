# Task: Copy an answer with its sources

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

A "Copy" button under each finished answer and summary puts it on the clipboard.

## Constraints & Context

- James asked for it (2026-12-30).
- The list of sources goes along, because marks such as [1] mean nothing elsewhere. A failed safety check goes along too.
- The clipboard belongs to the operating system. Other programs can read it, and Windows can send it to other devices if the user turned that on. The docs say so.

## Acceptance Criteria

- [x] Copies the answer without formatting marks, then the sources with file and page (test).
- [x] An answer that failed the safety check is copied with the warning first (test).
- [x] The button says "Copied" for a moment, also for screen readers, or that it did not work (test).
- [x] Works in a real browser (browser test). Docs updated. `make check` passes.

## Status

`done`

## Outcome

Built, and tried on the real app.
