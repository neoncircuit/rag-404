# Notes

- Recording: 16 questions (12 legal golden questions, two follow-ups with history, one off-topic, one about a drug) on three real PDFs in a temporary store, 8 switch combinations, both paths = 256 answers. Real embedding and re-ranking models. Texts for HyDE and rewriting came from `qwen2.5:7b` once and were then replayed, because they vary. The final answer was a fixed text; the prompt for it was compared.
- The recording repeated exactly without a change, then again after the change (same SHA-256, `c1dfa0e1757cc2827d17…`). 12 answers were refusals.
- `test_rerank_candidates.py` now passes its re-ranker to the constructor instead of swapping a private field. No other old test was changed.
