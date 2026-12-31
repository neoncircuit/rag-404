# Task: Five-minute slide deck before the live demo

**Sprint:** `sprint-007`
**Created:** 2027-01-01

## Goal

James can explain the project in five minutes with five slides, then start the live demo. Backup slides answer the most likely questions.

## Constraints & Context

- Every number comes from an MLflow run and names its source in the speaker notes (rule 7). The numbers and sources are in the plan below.
- The old "5 to 1" footnote story is left out: the failure did not reproduce (`docs/lessons.md`, Legal Baseline), so it cannot be defended in an interview.
- None of the copyrighted article's text on a slide. No personal details about past interviews.
- One HTML file that opens without a network: no fonts, scripts or pictures from another host. No new dependency. The PDF is made with the Chromium that Playwright already uses.
- Short sentences and simple English. At most about 30 words on a slide, apart from tables and diagrams; the rest is said aloud.
- Files: `docs/deck/index.html` (new folder inside `docs/`), `docs/deck_notes.md` (what to say, with times and sources), links in `README.md` and `docs/demo_script.md`, Layout in `AGENTS.md`. The PDF goes to `data/outputs/deck/`, not into git.
- The app does not change.

## Slides

| # | Slide | Time | Shows |
|---|---|---|---|
| 1 | Private documents cannot go to a cloud AI | 40 s | The problem, and the answer: everything runs on one laptop, built without LangChain or LlamaIndex |
| 2 | How an answer is made | 65 s | Diagram: document → passages → search → local model → answer with sources, with the four safety checks marked |
| 3 | I expected the advanced setup to win. It did not | 75 s | Table basic against full |
| 4 | My tests passed, then a simple question failed | 75 s | "What is his profession?" → why the search missed it → an overview of each document → before and after |
| 5 | What it cannot do yet, and what I would do next | 45 s | Weak on broad questions, small tests, no certification; next step; "Let me show you" |

Backup, shown only when asked: B1 the four safety layers and an attack that worked at first, B2 decisions and their price (local model, no framework, basic as default), B3 how two similar cases are kept apart, B4 how the answers were judged.

## Numbers

| Slide | Number | Source |
|---|---|---|
| 3 | Correctness factual 4.78 and 4.78, analytical 2.11 and 2.33; analytical recall 0.68 and 0.50; seconds per answer 3.5–4.4 and 7.6–8.2 (19 questions, 3 runs) | `docs/lessons.md`, Legal Baseline, Judged with Notes (2026-12-24) |
| 4 | Right answers 16, 16, 17 before and 24, 24, 24 after, of 26 new questions | `docs/evaluation.md`, First Questions, `confirm`: runs `abf8f32c` and `30935b2b` |
| B1 | False sum stated in 6 of 6 answers | the three `20261224` legal files, question `legal-injection-red` |
| B3 | Mixed-up answers 12 before and 0 after, of 99 (`basic`) | `docs/evaluation.md`, Mixed-up Documents: runs `2b2f2da9` and `25c368ac` |

The Results page shows one of the three runs, so slide 3 differs a little from step 4 of the demo. The notes say so.

## Acceptance Criteria

- [x] `docs/deck/index.html` has 5 main and 4 backup slides; arrow keys move between them
- [x] A search for `http` in the file finds no address that the page loads
- [x] Each slide fits without scrolling at 1366 x 768 and 1920 x 1080 (looked at in Chromium)
- [x] Every number on a slide is in the table above and equals its source
- [x] `docs/deck_notes.md` has what to say per slide, at most 650 words for slides 1 to 5 together, with time and source
- [x] The PDF has 9 pages, one per slide
- [x] `make check` exits 0

## Plan

1. Write the notes first and count the words, then the slides.
2. Look at every slide in both sizes, make the PDF, compare each number with its source.
3. Update README, demo script and Layout; review.

## Status

`review`

## Outcome

Built as planned. The deck is for the talk only; the demo script stays the source for the live part. Not rehearsed by James yet.
