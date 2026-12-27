# Review: Suggest and correct document types

**Verdict:** PASS

Written by the same session that built it, so it is no independent opinion.

- All criteria checked. `make check`, `pnpm build` and 23 browser tests exit 0.
- The mark of 9 in 10 is met with 24 of 26, but narrowly: one more mistake would have missed it.

## Risks that stay

1. **Articles: 0 of 2 right, both called judgments.** `p6-type-filter` is meant to keep an article apart from the judgment it discusses, so without a correction by hand it would fail in exactly that case. Decide on this before the filter relies on suggested types.
2. The set is small, mostly tidy and in English.
3. llama.cpp was not tried.
4. The copy for the Compare view does not get corrections. It uses no types.
