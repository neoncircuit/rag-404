# Review

**Verdict: PASS.** Code and review come from the same session, so nobody else has checked it.

| Criterion | Checked |
|---|---|
| Long prompt fits, with rules, sources and question | `test_long_chat_fits_in_both_answer_paths`, `test_rewriting_fits_as_well` |
| Newest pairs whole, short chat unchanged | `test_keeps_the_newest_whole_pairs_in_order`, `test_short_chat_has_all_messages_and_no_note` |
| Note, and safety check still passes | Tests; seen on 40 real answers |
| Real model | 61 questions in four chats: none cut, at most 2,930 of 4,096 tokens used |
| Checks | `make check` exits 0 |

## Found and fixed

1. A margin of 10% was smaller than the largest error measured. Now 20%.
2. With no message that fits, the rewriter asked the model with an empty conversation. Now it keeps the question.

## Residual risk

- The size is an estimate for Ollama. Text with more tokens than any tested could still be cut; the warning under the answer stays for that.
- Short follow-ups late in a long chat are weak: "And did the plaintiff win?" got no clear answer in 3 of 3 chats. Not compared with the version before the fix.
- The real chats ran before fix 2, which only matters if a single message fills the context.
