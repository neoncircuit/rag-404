# Review — p5-api-library

**Verdict: PASS**

Plan, code and review come from the same session, so this is a self-check, not a second pair of eyes.

## Checked

- `check.py` exit 0, 768 passed; frontend lint, 183 tests and build; `pnpm e2e` 12 passed.
- Real trial with `qwen2.5:7b` on a temporary store:
  - 251 chunks, more than the old limit of 200. The ruling from the last entry (name and amount) is in the final summary.
  - Largest prompt 1,717 tokens, and at most 2,229 with the reserved answer, of 4,096. Nothing was cut.
  - Stop freed the server after 1.4 s.
  - Create, switch and delete a collection; switch to `llama3.2:3b` and ask a question; `nomic-embed-text` refused with 404.
- Rule 3: listing and switching work for both backends. Rule 5: each layer has a test for summaries.

## Remaining risk

- See "Not run" in `handoff.md`.
- A summary can still contain mistakes of the model. Layer 4 looks for signs of an attack, not for wrong facts.
