# Notes

Measured on 2026-12-27 with `full`, `qwen2.5:7b`, three runs each before and after. **Not good enough to keep.** The change was taken out again.

Read by Claude, better in all three runs:

- Cause of Annie Leong's death: missing before, right after.
- Why the boy was not sentenced to death: now from the section of the law, before from a remark in a statement.
- Hypertension trial: 3.3 mmHg, before the wrong 13.3 mmHg.
- Shots that hit: right in 3 of 3, before 1 of 3.

Worse in all three runs:

- `legal-fact-caparo` (SJLS article): the three-stage test is no longer found, recall 1.0 to 0.5.
- `legal-recon-ruling` (SJLS article): "no specific ruling", before right in about 2 of 3.
- What Tan Chor Jin did according to the charge: the charge is longer than one part, and the new cut falls after "did use".

Unchanged and wrong: why the shots were no accident, what motive the court found, share of people with retinopathy.

Legal set with the local judge (weak, scores move a lot), mean of three:

| Measure | Before | After |
|---|:---:|:---:|
| Factual, recall@5 (pages) | 1.00 | 0.92 |
| Factual, correctness | 4.50 | 4.28 |
| Analytical, nDCG@5 (pages) | 0.64 | 0.57 |
| Analytical, faithfulness | 4.44 | 3.78 |
| Analytical, correctness | 2.94 | 2.94 |

Sources: `data/outputs/eval/sentence-cuts-before/` and `-after/`, MLflow experiment `rag-404`. The 23 questions were scored by keywords (53 and 61 of 69 right), which was too kind: it counted wrong reasons about the accident as right.

Why: every cut loses something. Cleaner cuts move the loss to other places, and parts of about 500 characters are too small for a charge or a three-stage test with its introduction.
