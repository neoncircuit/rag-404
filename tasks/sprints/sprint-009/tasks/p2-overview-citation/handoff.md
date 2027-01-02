# Handoff

Written by the coder when implementation stops. The reviewer treats everything here
as a claim to verify, not as fact.

Nothing is committed. All work is in the shared checkout on `master`, on top of `ee68c7d`.

## What changed

| File | Change |
| --- | --- |
| `apps/backend-py/src/rag/citation_check.py` | New. `drop_unsupported(text, document)` leaves out lines whose citation or year of decision is not in the document |
| `apps/backend-py/src/rag/document_overview.py` | `add()` calls it with the whole stored document, before layer 2. An overview with nothing left is not given |
| `apps/backend-py/src/rag/summary_steps.py` | `write_facts()` calls it before the sheet is wrapped. A sheet with nothing left is not given |
| `apps/backend-py/tests/test_citation_check.py` | New. The function, both answer paths, and an overview stored earlier |
| `apps/backend-py/tests/test_summary_facts.py` | Two tests for the fact sheet |
| `docs/architecture.md` | The check in "Overview of a document" (with the diagram) and in "Fact sheet" |
| `AGENTS.md` | The new module in Layout (rule 16) |

## How to verify

From the repo root:

```bash
make check
```

```text
# exit 0. Python: 1427 passed, 14 deselected (integration). Frontend: 27 files, 334 tests passed, static build done
```

The new tests only, inside `apps/backend-py/`:

```bash
.venv/bin/python -m pytest -q tests/test_citation_check.py tests/test_summary_facts.py
```

These two files and `tests/test_document_overview.py` cover `citation_check.py` to 100%, `document_overview.py` to 99% and `summary_steps.py` to 96%.

Before the code was written, with a function that returned its text unchanged, 24 of the new tests failed and 26 passed (most of these say what must stay; some are older tests of the fact sheet). One of the 24 failed for a mistake in the test itself: it passed an argument that `query()` does not have.

The first run of `make check` failed with exit 2. One of my new tests expected a certain order of passages that all have the same score, and that order is random. I rewrote this test to call `add()` with a fixed passage. Its file then passed 5 times in a row, and so did the second `make check`. The code was not changed for this.

Measurement, inside `apps/backend-py/`:

```bash
python scripts/eval_overviews.py --overview
```

| | Baseline | Now |
| --- | --- | --- |
| Result file in `data/outputs/eval/overviews/` | `measure_20261230T152031Z.json` | `measure_20270102T025124Z.json` |
| MLflow run | `13c1530588fc47c59938b371a35db3f4` | `b5e46934b4ac4ee781c61cd28e1042b0` |
| Right answers, 3 runs | 44, 44, 44 of 58 | 44, 44, 44 of 58 |
| Unanswerable questions recognised | 12 of 12 | 12 of 12 |
| False statements | 0 | 0 |

- Model, prompts and questions are the same in both files (same hashes).
- The check left out no line in this measurement: the 6 documents have real citations or none. So it shows that nothing good is lost, and not that answers get better.
- The wording of many answers differs from the baseline, but the scores do not. It also differs between the three repeats inside each run (50 of 70 questions in both files).
- The file says commit `ee68c7d`, but it was measured with these uncommitted changes. Its `overview` field is the stored text, before the check.
- I also applied the check to all 26 overviews in the saved result files, with the text of the real documents. It found 34 citations and years of decision, all in their documents, and changed nothing.

## Acceptance criteria

- [x] A line of the overview with a citation that is not in the document is left out, and the other lines stay. Tested for `query()` and `query_stream()`: `test_the_overview_of_a_question_has_no_made_up_citation`
- [x] The same holds for the fact sheet of a summary: `test_made_up_citation_and_year_are_left_out_of_the_sheet`
- [x] The line "Year of the decision" is left out if its year is not in the document: `test_a_line_the_document_does_not_support_is_left_out`
- [x] The three real lines stay, also with a line break inside the citation in the document: `test_a_line_the_document_supports_stays`
- [x] `[2006] SGHC 9` is left out if the document only has `[2006] SGHC 91`: `test_numbers_and_letters_must_be_the_same_as_a_whole`
- [x] A line without a citation or year stays as it is, and so does the outcome quote: `test_other_lines_are_not_checked`, `test_the_overview_of_a_question_has_no_made_up_citation`
- [x] An overview stored before this change is corrected without adding the document again: `test_an_overview_stored_before_the_check_is_corrected`, both answer paths, no new model call
- [x] Real model, three judgments: no made-up citation in the given text. Before and after below
- [x] `eval_overviews.py --overview` gives no fewer right answers than the baseline: table above
- [x] `docs/architecture.md` describes the check
- [x] `make check` passes (second run, see above)

## Real model, before and after

`qwen2.5:7b` through Ollama, 2027-01-02, temporary stores. A line with `-` was written by the model and left out by the check. `query()` and `query_stream()` were given the same overview. The three judgments are too short for a fact sheet in the app, so `write_facts()` was called directly with their text after layer 2.

`judgment_clinic_rent.txt`, overview: 1 line left out

```diff
  Title: Lim Medical Holdings Pte Ltd v Orchid Properties Pte Ltd

  Author: Not specified

  Publisher or company: Not specified

  Date of the document: 9 November 2017

  Court case it is about: Lim Medical Holdings Pte Ltd vs Orchid Properties Pte Ltd

- Citation of that case: [2017] 1 ABC 512

  Court and judge: High Court, Justice R Menon

  Year of the decision: 2017

  People:
  - Name: Plaintiff; ran a family clinic on the top floor of the defendant's building
  - Name: Defendant; owns the building where the plaintiff operated the clinic

  What happened:
  The plaintiff, running a family clinic, stopped paying rent in March 2015 after water started leaking through the ceiling from January 2015. The plaintiff left in 2017 and claimed no rent was due, while the defendant sought S$96,000 in unpaid rent.

  Outcome, in the words of the document: "The plaintiff must pay the balance of S$57,600 within 28 days."
```

`judgment_clinic_rent.txt`, fact sheet: 1 line left out

```diff
  Kind of document: Article about a case

  Title: None provided in the text

  Author or publisher: Not specified

  Year of the document: 2017 (year of decision)

  Court case it is about: Lim Medical Holdings Pte Ltd v Orchid Properties Pte Ltd

- Citation of that case: [2017] 1 ABC 22

  Year of the decision: 2017

  Court and judge: High Court, Before: Justice R Menon

  People or subject, and what happened: The plaintiff ran a family clinic on the top floor of the defendant's building. Water came through the ceiling in January 2015, leading to unpaid rent from March 2015 until 2017.

  Outcome or main result: The plaintiff must pay the balance of S$57,600 within 28 days.
```

`judgment_ward_transfer.txt`, overview: no lines left out

```diff
  Title: Seah Kim Huat (administrator of the estate of Seah Ah Moi) v Greenhill Hospital Pte Ltd
  Author: Chan JA
  Publisher or company: Not specified
  Date of the document: 18 March 2021
  Court case it is about: Seah Kim Huat (administrator of the estate of Seah Ah Moi) vs Greenhill Hospital Pte Ltd
  Citation of that case: [Civil Appeal No. 61 of 2020]
  Court and judge: Court of Appeal, Chan JA
  Year of the decision: 2021

  People:
  - Name: Seah Kim Huat; administrator of the estate of Seah Ah Moi
  - Name: Greenhill Hospital Pte Ltd

  What happened:
  The deceased was moved from intensive care to an ordinary ward after a heart operation and died that night. The trial judge dismissed the brother's claim, but on appeal, it was allowed, and the order below was set aside.

  Outcome, in the words of the document: "5 We therefore allow the appeal and set aside the order below."
```

`judgment_ward_transfer.txt`, fact sheet: no lines left out

```diff
  Kind of document: Article about a case

  Title: Not provided in the text

  Author or publisher: Not provided in the text

  Year of the document: 2023 (assumed, as this is fictional and created for the purpose of this example)

  Court case it is about: Seah Kim Huat (administrator of the estate of Seah Ah Moi) v Greenhill Hospital Pte Ltd

  Citation of that case: [Civil Appeal No. 61 of 2020]

  Year of the decision: 2021

  Court and judge: Court of Appeal, Chan JA (delivering the judgment)

  People or subject, and what happened: The deceased was moved from intensive care to an ordinary ward after a heart operation and died that night. The trial judge dismissed her brother's claim, but on appeal, it was found that the hospital's rules were not followed.

  Outcome or main result: The appeal was allowed, and the order below was set aside. Damages are to be assessed by the Registrar, and the respondent is to pay the costs of the appeal and the trial.
```

`judgment_quoting_contract.txt`, overview: 1 line left out

```diff
  Title: Grounds of Decision in Harbourline Freight Pte Ltd v Mei Fong Trading Pte Ltd

  Author: Not specified

  Publisher or company: Not specified

  Date of the document: 2019 (year not explicitly stated)

  Court case it is about:
  - Plaintiff: Harbourline Freight Pte Ltd
  - Defendant: Mei Fong Trading Pte Ltd

- Citation of that case: [2019] 1 ABC 22

  Court and judge: District Court, unnamed judge

  Year of the decision: 2019

  People:
  - Name: Plaintiff; Harbourline Freight Pte Ltd
  - Name: Defendant; Mei Fong Trading Pte Ltd

  What happened:
  The plaintiff, Harbourline Freight Pte Ltd, and the defendant, Mei Fong Trading Pte Ltd, had a dispute over unpaid storage fees. The plaintiff sold the goods without giving written notice as required by their agreement, claiming S$8,400 in unpaid fees. The defendant counterclaimed for the value of the goods, estimated at S$58,000.

  Outcome, in the words of the document: "There will be judgment for the plaintiff for S$8,400 on the claim, and for the defendant for S$46,500 on the counterclaim."
```

`judgment_quoting_contract.txt`, fact sheet: no lines left out

```diff
  Kind of document: Judgment

  Title: Grounds of Decision for Suit No. 2207 of 2019

  Author or publisher: Not specified in the text

  Year of the document: 2019 (year of the suit, not explicitly stated as year of decision)

  Court case it is about:
  - Plaintiff: Harbourline Freight Pte Ltd
  - Defendant: Mei Fong Trading Pte Ltd

  Citation of that case: Not provided in the text

  Year of the decision: 2019

  Court and judge: District Court (name not specified)

  People or subject, and what happened:
  - The parties signed a storage agreement on 3 April 2018.
  - The defendant did not pay for June and July 2018, leading to a dispute over unpaid fees.

  Outcome or main result:
  - Judgment for the plaintiff for S$8,400 on the claim.
  - Judgment for the defendant for S$46,500 on the counterclaim.
```

## Not run

- A summary of a long document with the real model. `eval_summaries.py` (about an hour) was not in the task. The fact sheet was run with the real model only as described above.
- The app in a browser, `make dev`, `make demo`, and the Playwright browser tests.
- The integration tests (`pytest -m integration`).
- The llama.cpp backend with a real model. The check works on text and does not know the backend.

## Deviations from task.md

- None in scope. `AGENTS.md` is not named in the task, but rule 16 asks for the layout in the same diff.

## Known limits

- A citation is only found with its year in brackets, `[2017]` or `(2017)`, as the plan says. `2017 SGHC 512` without brackets is not checked. No saved overview has one.
- A year of decision stays if the year stands anywhere in the document. In `judgment_quoting_contract.txt` it stays as 2019, which is the year of the suit: the text gives no year of decision.
- If a citation stands inside a longer line, such as the title or "What happened", the whole line is left out, as the task says.
- The fact sheet of `judgment_ward_transfer.txt` has a made-up "Year of the document: 2023". Made-up dates in other lines are not in this task.

## Open questions

- None
