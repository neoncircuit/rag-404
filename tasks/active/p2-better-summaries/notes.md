# Notes

State on 2026-12-30: built, tested, switched off. The measurement that decides about switching it on is still missing.

## Findings

- Cause: each section was summarised without knowing which case the document is about. A US case (*Ochoa*) was credited to the Singapore judge.
- Trial document (the law article, 3 summaries each, all in MLflow). The wording was adjusted on it, so it proves nothing:

| | MLflow run | Year of the case right | Wrong year | Seconds |
|---|---|---|---|---|
| Before | `ec96cc95` | 0 of 3 | 1 | 105 to 110 |
| Sheet as a list, first try | `8d754739` | 0 of 3 | 0 | 124 to 138 |
| Asked for both years in the final text | `831f568a` | 0 of 3 | 2 | 140 to 156 |
| Sheet as a form with a line for the citation | `4373ea8b` | 3 of 3 | 0 | 147 to 173 |

- A form with fixed lines works better than a list of wishes: only the form made the model copy "[1993] 3 SLR 317" from a footnote every time.
- After the last trial one sentence was added to the final prompt (do not mention the parts or the fact sheet). It was not tried yet.
- Still wrong: years of cited cases are invented. *Alcock* was dated 1988 and 1990, right is 1991. The patterns do not see this, so the summaries must be read.
- Two measurements were lost when WSL ran out of memory. The script now saves after every document.

## Next

1. `python scripts/eval_summaries.py`, then the same with `--context` (six documents, 3 runs each).
2. Read all summaries, and count wrong years of cited cases by hand.
3. James decides about switching it on. About 50 seconds more per summary on the article.
4. `src/rag/summarizer.py` has 257 lines, over the limit of about 200 (rule 13). Move the prompts or the combining out before the review.
