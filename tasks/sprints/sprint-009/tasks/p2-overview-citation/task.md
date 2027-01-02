# Task: Drop citations that the model made up

**Sprint:** `sprint-009`
**Created:** 2027-01-02

## Goal

An overview or a fact sheet names a case citation or a year of decision only if it stands in the document. Today a judgment without a citation can get an invented one, and every question about it is given that overview.

## Constraints & Context

- Found on 2027-01-01 with `data/eval/document_types/judgment_clinic_rent.txt`, which has no citation. Its overview said `[2017] 1 ABC 512` in one run and `[2017] 1 ABC 22` in another, after the example `[2010] 1 ABC 22` in the prompt.
- The same example is in two prompts of `config/prompt_templates.yaml`: `document_overview` (for questions, `src/rag/document_overview.py`) and `summary_facts` (for summaries, `src/rag/summary_steps.py`, `write_facts()`). Fix both with one function.
- Do not change the prompts. Their wording is part of the measured results and of `_version()`.
- No new switch. This is a check inside two features that have their own switch, like `is_quote()`. With a feature off, nothing changes.
- `is_quote()` cannot be used as it is: it needs 20 letters, and `[2006] SGHC 9` has 10. It also ignores where a number ends, so `[2006] SGHC 9` would pass if the document only has `[2006] SGHC 91`.
- `CITATION` in `src/rag/document_names.py` does not match a citation with a volume, such as `[1993] 3 SLR 317`. Do not widen it: the search for named cases uses it.
- Citation lines that the model really wrote, and that must stay: `[1972] SGCA 5 Cr App 22/1970`, `[1993] 3 SLR 317 (Pang’s case)`, `- Citation: [2007] SGHC 77`. In the PDF a line break can stand inside a citation.
- `src/rag/pipeline.py` must not grow. Both answer paths call `DocumentOverviews.add()`, so a check there covers both (rule 5).

## Acceptance Criteria

- [x] A line of the overview with a citation that is not in the document is left out, and the other lines stay. Tested for `query()` and `query_stream()`
- [x] The same holds for the fact sheet of a summary
- [x] The line "Year of the decision" is left out if its year is not in the document
- [x] The three real lines under Constraints stay, also with a line break inside the citation in the document
- [x] `[2006] SGHC 9` is left out if the document only has `[2006] SGHC 91`
- [x] A line without a citation or year, such as "Not applicable", stays as it is, and so does the outcome quote
- [x] An overview that was stored before this change is corrected without adding the document again (test: put an overview with a made-up citation in the store, then ask)
- [x] With the real model, the overview given to a question and the fact sheet contain no made-up citation for `judgment_clinic_rent.txt`, `judgment_ward_transfer.txt` and `judgment_quoting_contract.txt`. `handoff.md` shows the text before and after the check
- [x] `python scripts/eval_overviews.py --overview` gives no fewer right answers than the last saved `measure` run with the overview on (`data/outputs/eval/overviews/measure_20261230T152031Z.json`: 44 of 58 in all three runs, 12 of 12 unanswerable questions recognised, no false statements). The result file and MLflow run are named in `handoff.md`
- [x] `docs/architecture.md` ("Overview of a document", with its diagram, and "Fact sheet") describes the check
- [x] `make check` passes

## Plan

1. Write the failing tests first, in `tests/test_document_overview.py` and `tests/test_summary_facts.py`. If a file would pass 200 lines by much, use a new test file for the function.
2. Add a small module in `src/rag/` with one function: text of the model and text of the document in, text without the unsupported lines out. Find citations by pattern (year in brackets, optional volume, letters, number). Compare them word by word, so that spaces, line breaks and dots do not matter but whole numbers do.
3. Call it in `DocumentOverviews.add()`, before layer 2. `get_index_chunks()` already reads the whole document there, so stored overviews are covered without a new model call and `_version()` stays.
4. Call it in `SummarySteps.write_facts()` before the sheet is wrapped.
5. Update the docs, run the real model and the measurement, write `notes.md` and `handoff.md`.

## Not in this task

- A citation that stands in the document but belongs to another case. The check cannot see that; say so in `docs/architecture.md`.
- Made-up names or dates in other lines of the overview.
- A made-up citation in the answer itself.

## Status

`done`

## Outcome

A line with a case citation or a year of decision is given to the model only if it stands in the document (`src/rag/citation_check.py`). This holds for overviews, also those stored earlier, and for the fact sheet of a summary. With the real model, three made-up citations in the three test judgments were left out. The measurement stayed at 44 of 58 right answers. A citation without brackets around the year is not checked, and a year stays if it is anywhere in the document.
