# Task: Make it obvious that an LLM writes the answers

**Sprint:** `sprint-008`
**Created:** 2027-01-01

## Goal

Someone who watches the page for the first time can tell that an AI model writes the answers, which one it is, and when it is at work. A refusal is not mistaken for a broken model.

## Constraints & Context

- James could not tell that a language model answers. In a live demo on 2026-12-30 the page named no model; the menu and the line under the answer came later and are easy to miss.
- The server sends `sources` together with the first word. So while the model reads the prompt, the page says "Searching your documents…" and the text "Writing the answer…" is hardly ever seen.
- Do not write "on this computer": `OLLAMA_HOST` can point to another machine.
- Do not write "no AI was asked" on a refusal for weak evidence: query rewriting (and HyDE) may have used the model for the search.
- `src/rag/pipeline.py` must not grow. `query()` and `query_stream()` keep the same answers.

## Acceptance Criteria

- [x] The button says `AI model: <name>`, and its list says in one line that the model in use writes the answers
- [x] After the search and before the first word, the page says `The AI model <name> is writing the answer…`; while searching it does not
- [x] The finished answer and its copied text say `Written by the AI model <name>`; the line stands above the answer
- [x] Both kinds of refusal say that the AI model was not asked to write an answer, and name no model
- [x] `sources` is sent before the model starts to write, with the name of the model (null for a refusal); `docs/web_api.md` says so
- [x] The page fits a width of 360 pixels (browser test)
- [x] `make check`, `pnpm build` and `pnpm e2e` pass; looked at once in the real app

## Plan

1. Backend: `AnswerStream.announce()` records the sources and hands over an empty text, so the API can send `sources`. Add `model` to that event.
2. Page: keep the model from `sources`, new `Byline` above the answer, wording of the menu, refusals and copy.
3. Docs: `web_api.md`, `README.md`, a sentence to say in `demo_script.md`.

## Status

`in review`

## Outcome

The page names the AI model on the button, while it writes, above every answer and in copied text. The server now sends the sources as soon as the search is done. Before, it sent them with the first word, so the page said "Searching your documents…" while the model was already at work. A refusal says that the model was not asked to write an answer.
