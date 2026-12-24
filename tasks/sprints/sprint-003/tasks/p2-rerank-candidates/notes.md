# Notes: p2-rerank-candidates

## Trial before building (search results only, `full`, page recall of analytical questions)

| | 5 candidates | 20 candidates |
|---|:---:|:---:|
| Re-ranker decides | 0.49 | 0.57 |
| Both orders combined | 0.49 | 0.58 |

So the number of candidates matters, not how the orders are combined. In the same trial HyDE lowered recall of the plain vector search (0.54 to 0.47 with recursive chunks, 0.68 to 0.57 with sentences). Worth its own test in `p2-fix-eval`.

## Evaluation

`data/outputs/eval/20261224-1731_legal.json`, `-1740_`, `-1802_`, in MLflow. Local judge (`qwen2.5:7b`), so its scores are not compared with the Gemini baseline. The files name commit `4e27dda`, because the change was not committed yet; `rerank_candidates: 20` in their settings shows it.

Read by Claude, not checked by James: summary and author's position right in 3 of 3, *Caparo* right in 3 of 3, ruling clear in 2 of 3. `legal-recon-principles` is still wrong in all three.

Re-ranking takes 24 ms for 20 chunks and 13 ms for 5 on this GPU.
