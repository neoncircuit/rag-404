# Notes: p3-prepare-demo

Real trial on 2026-12-25 with the real `run.sh`, `qwen2.5:7b` on the GPU and a temporary vector store and audit log. One run each, so the times are only a guide.

| Situation | Time |
|---|---|
| `./run.sh --demo`, nothing loaded, until "Demo ready" | 87 s |
| Test question in that run (model read from disk) | 34 s |
| Next question after preparing | 2.8 s |
| Same question without preparing (model unloaded, files still cached) | 14.0 s |
| Preparing again while the app runs | 4 s |

- Ollama on this computer unloads a model after 2 idle minutes. After preparing, `ollama ps` showed 3 hours, and a later question without `keep_alive` moved the end time instead of resetting it.
- Preparing also works on an app that is already running.
- Found on the way: `tests/test_mlflow_pipeline_integration.py` opens the real `data/embeddings/chroma` and changes a counter in it. It adds and deletes nothing. Now `p2-test-store` in `tasks/todo.md`.
- For `p3-demo-script`: the injection guard is off by default, so the step "injection blocked" needs `refuse_injection: true` in the config.
- For `p3-compare-mode`: `full` was measured with recursive chunks, but the app stores sentence chunks. Comparing both as measured needs the article stored twice.
