# Review

**Verdict: PASS.** Code and review come from the same session, so nobody else has checked it.

| Criterion | Checked |
|---|---|
| Replaces the question and what follows, sends only what came before | `edit-question.test.tsx`, browser test, and on the real model |
| Says what goes; Cancel and Escape change nothing | Tests |
| Name of the chat | Tests for both cases |
| Not while an answer is written | Test. Another open collection uses the same `canAsk`, which older tests cover for the question box, not for Edit |
| Delete any chat | Tests, and on the real app |
| Keyboard, 360 pixels | Browser test; looked at in Night shift dark at 1366 and 390 pixels |
| Checks | `make check` exits 0, 276 page tests, build, 25 browser tests |

## Residual risk

- An edited question cannot be undone after it was sent. The page says so before.
- An edited question uses the settings and document types chosen now, not those of the old question.
