# Notes

Trial on 2026-12-30: 12 natural questions on the law article, 3 times each, `basic`, Domain legal, `qwen2.5:7b`. Counted with loose patterns by a throwaway script, not in MLflow, so not to be quoted in docs or slides.

| Given to the model | Right, of 36 |
|---|---|
| Today: up to 5 passages | 21 |
| Up to 10 passages, lower limit | 22 |
| Today, plus the first 5 passages of the document | 22 |
| Today, plus the fact sheet | 32 |

- Failed 3 of 3 today: Lim Djoe Phing's profession, who is the plaintiff, who is the defendant, when was it decided, who wrote the article.
- With the fact sheet: profession 2 of 3 (the sheet does not say which party the neurosurgeon is), who wrote it 0 of 3 (the sheet named the journal), all others 3 of 3.
- The prompt used about 1,000 of 4,096 tokens, so there is room for a sheet of 300.
- The patterns are generous: "What did Lim Djoe Phing do wrong?" counted as right today although the answer said that the details are missing.
