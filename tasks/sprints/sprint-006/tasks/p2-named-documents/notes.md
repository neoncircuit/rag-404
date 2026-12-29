# Notes: Search the document that the question names

- Cause: the title stands on the first page, so a question with the title finds that page and not the answer.
- Changed after the `measure` questions: no names for acts and files; the first passage of the judgment is always added, because the judge and lawyers stand only there.
- Changed after the `confirm` questions: search with the title if nothing fits without it.
- `_format_history` moved from `pipeline.py` to `query_rewriter.py`, which had the same code. `pipeline.py` went from 679 to 665 lines.
- The four new judgments have readable text on every page. `[1972] SGCA 5` has a cover page, so its title is found later in the text. They have no type label yet.
