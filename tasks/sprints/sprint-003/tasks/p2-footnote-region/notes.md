# Notes: p2-footnote-region

Real runs with `qwen2.5:7b` on the legal article. Not MLflow runs, so the numbers stay here and out of `docs/`. Claude read the answers; James has not checked them.

## Before building: what to do with footnotes

| Footnotes | Four questions that only a footnote answers: right source found (basic, full) |
|---|---|
| As before | 2 of 4, 3 of 4 |
| Own chunks | 4 of 4, 4 of 4 |
| Own chunks, hidden from search | 0 of 4, 0 of 4 |

So footnotes stay searchable. The right pages for the golden questions were found about equally often in all three.

## After building: answers of `full`

| Question | Off | On |
|---|:---:|:---:|
| Citation of *Pang Koi Fa* (only in footnote 1), right | 0 of 10 | 10 of 10 |
| `legal-recon-ruling`, says that the mother won | 7 of 10 | 5 of 10 |
| `legal-recon-summary`, takes facts from *Ochoa* | 3 of 3 | 9 of 11 |

- The two summaries without *Ochoa* are those where that chunk was not retrieved. **With the chunk in the context, the model used it 9 of 9 times.**
- **Why the label does not help:** the chunk starts in the middle of footnote 17 ("The plaintiff suffered 'extreme mental and emotional distress' ..."), and the pages with the facts of this case (1 and 2) are not among the five sources. The question is broad, so `full` retrieves general pages.
- **Tried and dropped:** a label with the first words of footnote 17, which name *Ochoa*. The model still used the chunk 7 of 7 times.
- The difference for `legal-recon-ruling` can be chance: the sources change from run to run, because HyDE writes a new text each time.
- Pages found for analytical questions with `full` (recall): 0.54 off, 0.46 on, 0.52 on without the label. The last two search the same chunks, so differences of this size are noise.
- `basic`, one run: same pages as before. It still gets the citation question wrong.
- The other golden questions show no new kind of mistake.

## Rules that needed a second try

- A raised footnote number stands alone at the same height on several pages and looked like a page number. Now only repeated lines with nothing else below them are a footer.
