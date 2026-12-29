# Task: Offer a summary of the whole document when a question asks for one

**Sprint:** `sprint-006`
**Created:** 2026-12-30

## Goal

A chat question that asks for a summary of a whole document is not answered from five passages. The page offers the real summary instead.

## Constraints & Context

- Found by James in a live run (2026-12-30): "summary of the case" mixed the case of the article with a 13-year-old boy from a case that it only cites. Repeated on the real model: "Summarise the case." 6 of 6 answers with the boy, "Give me a summary of the case." 2 of 6, "Can you summarise this document?" refused 6 of 6.
- The safety check cannot see it: the words are in the document, only the connection is wrong.
- In the page, not the API: the page knows the documents and has the summary. Answers of the API and the evaluation stay the same.
- Only requests about a whole document. "Summarise the three-stage test" is a question that the search can answer.
- The user can still ask anyway, because a pattern can be wrong.
- Not in the Compare view, which has no summaries.

## Acceptance Criteria

- [x] The three wordings above and "What is this document about?" get the offer, and nothing is sent. Questions of the demo script and requests about one topic are sent as before (test).
- [x] The offer starts the summary of the only document, or of the one chosen if there are several (test).
- [x] "Ask anyway" sends the question unchanged, also for an edited question. "Close" sends nothing (test).
- [x] The offer belongs to its chat, and nothing is offered in an empty collection (test).
- [x] Works with the keyboard and at 360 pixels (browser test). Tried on the real app.
- [x] Docs updated. `make check`, build and browser tests pass.

## Status

`done`

## Outcome

Built. The summary itself still makes mistakes with names and dates; see review.
