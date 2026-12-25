# Notes: p2-source-name

Trials on 2026-12-25 with `qwen2.5:7b`, the real app and a temporary store.

| | Before | After |
|---|:---:|:---:|
| 19 checked questions x 3, answers with a path | 3 of 57 | 0 of 57 |
| Answers with a citation number | 48 of 57 | 48 of 57 |
| Median seconds | 2.2 | 2.3 |

- The retrieved passages were identical. Claude read all 57 pairs: same substance, including the known weak answers (`legal-recon-principles`, `legal-analytical-second-third`). James has not checked them.
- One difference: for `legal-fact-parties` the answer used to leave out the plaintiff's name (3 of 3), now it says that the name is not given (3 of 3).
- Chats, both orders and both domains of `p3-demo-script`: 157 of 157 as expected by a word check, no path. The last of 40 chats was cut off by the time limit of the trial.
- Scores in `docs/lessons.md` were measured with the source line in the prompt.
