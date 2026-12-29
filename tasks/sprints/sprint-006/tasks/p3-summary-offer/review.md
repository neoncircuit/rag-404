# Review

**Verdict: PASS.** Code and review come from the same session, so nobody else has checked it.

| Criterion | Checked |
|---|---|
| Wordings | 17 that get the offer and 10 that do not, in `summary-offer.test.tsx` |
| Summary of the only or the chosen document | Tests, and one document on the real app |
| Ask anyway, Close, edited question | Tests |
| Belongs to its chat, not without documents | Tests |
| Keyboard, 360 pixels | Browser test |
| Checks | `make check` exits 0, 324 page tests, build, 27 browser tests |

## Residual risk

- **The summary is not reliable for names and dates.** Of 4 summaries, three gave a wrong year for the case and one mixed two cases. This task only leads away from a worse answer.
- Other wordings, other languages and other broad questions still go to the search.
- The Compare view and the API answer such questions as before.
