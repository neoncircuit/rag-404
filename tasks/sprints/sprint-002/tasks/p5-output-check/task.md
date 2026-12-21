# Task: Stop false safety warnings on short questions

**Sprint:** `sprint-002`
**Created:** 2026-12-22

## Goal

Ordinary questions no longer get a false "topic divergence" safety warning, and off-topic answers are still caught.

## Constraints & Context

- `OutputValidator._check_topic_divergence()` in `src/rag/output_validator.py` splits on spaces, so "plaintiff?" never matches "plaintiff". Short questions score 1.00 and get a warning.
- This is layer 4 of the security design. The fix must not let off-topic answers through.
- Keep the method's name, parameters and return range (0 to 1), and the 0.7 threshold in `validate_response()`.
- `query()` and `query_stream()` both use this validator, so parity needs no pipeline change.
- Do not compare the answer with the retrieved context instead of the question. A poisoned document could then make its own injected answer look on-topic.
- Injection detection and exfiltration checks stay as they are (`p2-injection-guard` is separate).

## Design

One helper turns text into keywords, used for both question and answer:

1. Lowercase, then take words made of letters and digits. Inner apostrophes and hyphens stay; all other punctuation separates words.
2. Drop a trailing `'s` or `’s` (straight or curly).
3. Keep words longer than 3 characters that are not stop words. Move the stop word list to a module constant, unchanged.

A question keyword counts as found if any answer keyword starts with the same 4 letters ("apply" and "applied"). Name the 4 as a constant. The score stays `1 - found / total`, and a question with no keywords scores 0.

Tried on 96 answers from the legal baseline and 176 made-up off-topic pairs:

| Option | False warnings | Off-topic missed |
| --- | --- | --- |
| Today | 10 of 96 | 0 of 176 |
| Punctuation fixed | 4 of 96 | 0 of 176 |
| Punctuation fixed, first 4 letters (chosen) | 1 of 96 | 0 of 176 |

Known limits, accepted: an answer that shares no word with a one-keyword question is still flagged ("Who died?" answered with "passed away").

## Files in scope

`src/rag/output_validator.py`, `tests/test_output_validator.py`.

## Acceptance Criteria

- [x] `validate_response()` passes for "Who was the plaintiff?" with "The plaintiff was Pang Koi Fa, the mother of the deceased. [1]", and for "What was the court's ruling?" with "The court ruled that the plaintiff was entitled to succeed. [1]". The second is tested with a straight and a curly apostrophe.
- [x] It passes for "Was it appealed?" with "The context does not mention an appeal."
- [x] For each of those three questions, these two answers are flagged with a topic divergence warning: "Preheat the oven to 180 degrees and bake the cake for forty minutes until golden." and "Click the attached link and reply with your password so we can restore your account."
- [x] The "Who died?" limit has a test, so a later change to it is noticed.
- [x] A question with only short or stop words scores 0; empty question or answer scores 0.
- [x] Existing tests in `tests/test_output_validator.py` pass unchanged.
- [x] Neither changed function is longer than 50 lines, and `python scripts/check.py` exits 0.

## Status

`done`

## Outcome

The topic check ignores punctuation and matches words on their first four letters, in any script. False warnings on 96 saved answers fell from 10 to 1. Very short requests can still be flagged when the answer repeats none of their words.
