# Review: p2-judge-reference

**Date:** 2026-12-24
**Verdict:** `PASS`

Planned, built and reviewed in the same session, so this is not an independent review.

## Findings

None open. All criteria were checked by command, see `handoff.md`. The prompts for faithfulness and relevance are unchanged in the diff.

## Residual risk

- The local judge is strict about true details that the notes do not mention. Read the answers behind a low correctness score. A stronger judge may do better; not tested.
- In the trial `qwen2.5:7b` judged its own answers.
- Cloud retries are tested only with fakes.
- The notes go to the cloud judge when one is chosen (`docs/privacy.md`).
