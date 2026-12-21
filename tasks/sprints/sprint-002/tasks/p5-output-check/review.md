# Review

**Verdict: PASS** after the fix below, made by the reviewer at James's request ("review and fix").

## Findings (fixed)

1. The word pattern matched only unaccented English letters, while the task says letters and digits. Questions in another script had no keywords, so the check was silently skipped. The pattern now covers every script, with a test.
2. The test for questions without keywords covered short words but not stop words. Added.

## Verified

- Re-run with the final code on 96 saved baseline answers: 1 false warning, down from 10. None of 176 off-topic pairs missed.
- The new tests fail against the old code.
- `python scripts/check.py`: exit 0.
- Injection and exfiltration checks, the 0.7 threshold and existing tests are unchanged.

## Residual risk

- A question with one or two keywords is still flagged when the answer uses none of them. This includes "Who died?" and likely requests such as "Summarise this document", if the answer does not repeat a word from the question.
- Languages written without spaces, such as Chinese, count a whole phrase as one word, so they can still get false warnings.
- The check does not catch injected answers that stay on topic (`p2-injection-guard`).
