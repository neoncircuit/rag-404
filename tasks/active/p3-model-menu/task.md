# Task: Choose the model beside the question and name it with every answer

**Sprint:** `sprint-006`
**Created:** 2026-12-31

## Goal

The user chooses the model beside the question, as in other chatbots, and every answer says which model wrote it.

## Constraints & Context

- Asked for by James on 2026-12-31. Switching exists (`PUT /api/models/current`), but its menu is hidden in Settings and answers name no model.
- Only installed local models, no download (rules 1 and 2). Both backends (rule 3). No new dependency.
- A choice in a plain select would switch with every arrow key, so the menu is a button with a list.
- Only `qwen2.5:7b` was measured for this app. The page must not suggest that others are as good.
- No RAG code changes, except that `AnswerStream` remembers who answers.

## Acceptance Criteria

- [x] `done` has `model`: the name of the model that wrote the text, null if the pipeline refused. The name is fixed when the answer starts (`tests/test_answer_usage.py`)
- [x] `GET /api/models` says for each model whether it was tested, from `web.tested_models` (`tests/test_api_llm_models.py`)
- [x] The menu stands beside the question in Chat and Compare, works with the keyboard, closes with Escape or a click elsewhere, and is gone from Settings (`tests/model-menu.test.tsx`)
- [x] A model that was not tested is marked in the list, and a note says so while it is used
- [x] Answers and summaries name their model, also after a switch and when copied
- [x] The page fits 360 pixels with the menu open (`e2e/library.spec.ts`)
- [x] `make check` exit 0 and all browser tests pass
- [x] Tried on the real app: switch to another model, ask, switch back; older answers keep their name

## Plan

1. Failing tests. 2. `AnswerStream.model`, `done`, `tested`. 3. Hook, menu, note, name line. 4. Docs. 5. Checks and a real run.

## Status

`review`

## Outcome

Built as planned. Only `qwen2.5:7b` is marked as tested. In a short trial `llama3.2:3b` called a tax question harmful, which shows why the mark is there.
