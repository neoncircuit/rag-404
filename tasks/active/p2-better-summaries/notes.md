# Notes

State on 2027-01-01: built, tested, measured, and switched on after James agreed.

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

## Measurement on 2027-01-01

Runs `01cab132` (off) and `71a3addc` (on), commit `ff27139`, results in `docs/evaluation.md`. Counted false statements, each looked up in the document. Numbers are the summary of that document.

| Document | Off | On |
|---|---|---|
| wong-mimi | 1: Chieko is the accused's daughter; decided in September 2026; the first appellant threw the liquid. 2: two men; her sister threw it; decided in September 2026. 3: the husband was there; a separate legal case | 1: victim is the employer; Chieko identified Wong Mimi at the parade. 2: found guilty with another individual |
| took-leng-how | 1: two cases; the mother lived with Kelvin Eng. 2: last seen on 10 September | none |
| constance-chee | 1: decision on the killing deferred. 2: Neo found guilty; Sindee is Neo's wife; Kittiduangrat is an ex-partner who abducted her; the accused exploited Sindee. 3: four doctors made the psychiatric report; Sindee's workplace | 2: kidnapping left open. 3: the accused took her own daughter |
| tan-chor-jin | 3: Ah Chwee helped to plan it; the 3 am return and the robbery at about 7 am are one event | 1: victim is a woman. 2: gun found near where he was last seen with the victim. 3: victim is a woman; the car change is on 14 February |
| norvasc | 1: limit 1.0%; no effect on heart muscle. 2: limit 1.0%. 3: limit 1.0% | none |
| retinopathy | 1: 3,280 participants (only the Malays) | none |
| Together | 25 in 13 summaries | 9 in 7 summaries |

Cut off in the middle of a sentence: off norvasc 2; on constance-chee 1 and 3, tan-chor-jin 1, 2 and 3.

Two leftovers of the prompt with the sheet: "Part 1" and "Part 2" are still mentioned in took-leng-how 1 and norvasc 2, and the medicine leaflet "does not pertain to any court case" (norvasc 1 and 2).
