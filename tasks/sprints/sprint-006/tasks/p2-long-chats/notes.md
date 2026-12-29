# Notes

- First version counted 3 bytes per token. It worked, but used only about 60% of the context and dropped more than needed. Replaced by the model's own `count_tokens` with a margin.
- The estimate for Ollama counts digits apart. Compared with `prompt_eval_count` of `qwen2.5:7b` on 43 parts of 22 test documents: 0.86 to 1.23 of the real count. The worst were tables of `plos-hypertension-trial-2022.pdf`.
- A margin of 10% did not cover that (1 / 0.86 = 1.17), so it is 20%. The trial was stopped and repeated with it.
- `count_tokens` is not used for chunks (the pipeline passes no tokenizer), so chunks and earlier measurements stay the same.
