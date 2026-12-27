# Review: Keep facts of different documents apart in an answer

**Verdict:** PASS, with one criterion not fully met

Written by the same session that built it, so it is no independent opinion. The hand count was not blind either.

- One question is still mixed up in the full setup. Reported in `docs/evaluation.md`, not hidden.
- The first words of a document go through layer 2 and stand inside the untrusted text. Quotes are replaced, so they cannot end the quotation. The rule stands outside.
- Residual risk: answers sometimes repeat the first words of a document. Two forms that begin alike are told apart by a number only, which says little to the model.
