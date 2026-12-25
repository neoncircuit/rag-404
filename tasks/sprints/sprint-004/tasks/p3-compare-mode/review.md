# Review: Compare mode

Code and review come from the same session, so this is not an independent review.

## Findings, all fixed

1. The state "comparing" was worked out from the answers. A stop exactly between the two could have left the page waiting for ever. It is a state of its own now.
2. Two mocked tests loaded the real embedding model after the code moved. They use a fake again (rule 10).
3. A copy filled through the page would have had the chunks of `basic` under the name `full`. The chunking rule is checked now.
4. Demo question 1 made `full` add an altered quotation. Step 5 uses another question.

## Rules

- 4: hidden without a copy, tests for on and off. 5: both setups use `query_stream()` with all layers and the question guard. 7: no trial times in the docs. 13: `pipeline.py` has 730 lines.

## Residual risk

See "Not run" in `handoff.md`.

**Verdict: PASS**
