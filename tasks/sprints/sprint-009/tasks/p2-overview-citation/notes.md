# Scratchpad & Notes

Disposable working memory for this task. Anything permanent belongs in
`task.md`, `docs/`, or the sprint retrospective — not here.

## Observations

- The model still makes up citations with the present prompts: `[2017] 1 ABC 512` (overview) and `[2017] 1 ABC 22` (fact sheet) for the clinic, `[2019] 1 ABC 22` (overview) for the contract. All follow the example in the prompt.
- `[1994] 171 – 182` (pages of a journal) looks like a citation but has no law report. The pattern needs a capitalised name between year and number, so this line is not checked.
- The three test judgments fit in one section, so the app writes no fact sheet for them. `write_facts()` had to be called directly.

## Attempted Approaches

- Comparing lists of words: fails for `S.L.R.` and `SLR`. Now the letters of a citation may have dots or spaces between them, while numbers are compared as a whole.
- A test that asked a question and looked at the passages failed in some runs: all passages have the same score with the fake embeddings, so their order is random.

## Blockers / Questions

- None

## References

- Result: `data/outputs/eval/overviews/measure_20270102T025124Z.json`, MLflow run `b5e46934b4ac4ee781c61cd28e1042b0`
