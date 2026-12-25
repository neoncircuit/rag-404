# Task: Keep file paths out of answers

**Sprint:** `sprint-004`
**Created:** 2026-12-25

## Goal

An answer never shows where a file is stored. Before, 13 of 120 trial answers repeated `(Source: /tmp/tmpXXXX.pdf)` from the text given to the model, although `docs/web_api.md` says that paths are never sent.

## Constraints & Context

- James agreed to this exception from the sprint rule "no changes to how answers are written".
- The backlog note wanted to give the model the document's own name instead. Not done: the person who names a file would then write into the prompt, and no safety layer checks names. The page already lists file and page next to each number.
- Documents stored earlier must be fixed too, without adding them again.

## Acceptance Criteria

- [x] No prompt of `query()`, `query_stream()` or the summary holds the path or the name of an uploaded file, with and without history (`tests/test_context_without_paths.py`)
- [x] The page still gets the file name of each source (same test)
- [x] The 19 checked questions, three times each before and after on the real model: no path afterwards, and no answer got worse in substance
- [x] The demo questions still give the described results in complete chats
- [x] `make check` exits 0

## Status

`done`

## Outcome

One line in `Retriever.format_context()`: the model now reads `[1]` and the text. 0 of 57 checked answers and 0 of 157 chat answers showed a path or file name.
