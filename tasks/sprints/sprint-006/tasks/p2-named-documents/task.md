# Task: Search the document that the question names

**Sprint:** `sprint-006`
**Created:** 2026-12-29

## Goal

A question that names a stored case or act is answered from that document. Today the name of a case leads the search to its first page, so the verdict, for example, is not found.

## Constraints & Context

- Found on 2026-12-29 with `[2006] SGHC 9`: naming the case lost the verdict, the weight and the reasons, and one answer said that the four-year-old victim had lent money.
- James added `[1972] SGCA 5`, `[2001] SGHC 357`, `[2005] SGHC 154` and `[2006] SGHC 9` to `data/samples/`. They stay out of git.
- Off by default (`advanced_rag.named_documents`, AGENTS.md rule 4). James decides about turning it on.
- `query()` and `query_stream()` stay at parity (rule 5). Nothing found in the named document means a refusal (rule 6). `src/rag/pipeline.py` does not grow (rule 13).
- No model call to find the name: slow, and not the same every time.
- The questions are written before the fix. `try` is for adjusting, `measure` only for the result.

## Acceptance Criteria

- [ ] A document is found by case title, citation, short name of a party ("Anthony Ler", "Mimi Wong") or file name; similar names of others do not match
  - All but the file name and acts, which were taken out on purpose: a question that named the Arms Offences Act lost its answer in a judgment
- [x] The search is limited to the named documents in all setups, together with the filter by type
- [x] Off: same search and same prompt as before. Tests for on and off, and for both answer paths
- [x] Before and after measured with `basic` and `full`, three runs each, in MLflow
- [x] The older question sets (`mixups`, `types`) are measured with it on, to see if it harms them
- [x] `docs/evaluation.md`, `docs/architecture.md` and the commands in `AGENTS.md` are updated
- [x] `make check` exits 0

## Status

`done`

## Outcome

Named cases are searched alone when the feature is on. On 19 new questions the right answers rose from 9 to 13 (`basic`) and from 12 to 15 (`full`). Off by default; James decides. Numbers: `docs/evaluation.md`, Questions That Name a Case.

