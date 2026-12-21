# Review

**Verdict: PASS** after the fixes below, made by the reviewer at the human's request ("review and fix").

As handed over, the verdict would have been CHANGES REQUESTED: the checks passed, but the baseline numbers would have been wrong.

## Findings (all fixed)

1. **MLflow runs were empty** (hard rule 7). Both smoke runs had no params or metrics; the fake client hid it. Each configuration now logs its settings and aggregates, after the work is done, so an MLflow failure cannot lose results.
2. **`full` never reranked** (older bug in `src/rag/reranker.py`). `rerank()` re-checked the config switch, so `use_reranking=True` did nothing, against `docs/lessons.md`. Guard removed; app defaults are unchanged. The runner stops if the reranker model cannot load.
3. **Correct refusals were scored as wrong.** Seven common wordings added to `refusal_phrases`.
4. **`.env` was not loaded**, so a Gemini judge would not find its key.
5. **MLflow down hung the runner** for over 55 s; now about 2 s, with a warning.
6. **Latency included judge time.** Now covers only the pipeline query, and is averaged.
7. The generation model default came from the judge config; the system prompt was guessed from the row id; a self-judging model gave no warning.
8. Documents producing no chunks, `--limit 0`, and runs where every question failed all exited 0. All now exit 1.
9. A second run in the same minute overwrote the first JSON. `git_commit` did not show uncommitted changes.
10. Bare built-in exceptions replaced with `EvaluationError`; circular import between `runner.py` and `run_config.py` removed by splitting modules.
11. `models/reranker/` was not gitignored.

Outside the task's file list: `src/rag/reranker.py`, `config/model_config.yaml` (phrases), `docs/lessons.md` (correction), `.gitignore`, `tests/test_reranker.py`.

## Verified

- `python scripts/check.py`: exit 0.
- Real Ollama run, 9 questions x 2 configurations: exit 0, 2 min 30 s, no errors, 15 params and 83 metrics per MLflow run, `data/embeddings/` unchanged. Run on a scratch golden subset, before finding 11 and the last two refusal wordings; those answers were re-scored afterwards and all 8 refusals are recognised.
- Medical domain without its golden file: exit 1, names the file.

## Residual risk

- No cloud judge was called. Gemini 2.5 Flash may spend its 128-token limit on thinking and return no score; the preflight sends a real judging prompt to catch that.
- The refusal metric matches wording, so out-of-scope and injection answers must also be read by hand (added to `p1-baseline-run`).
- The smoke runs' MLflow entries remain in experiment `rag-404`; they are not baseline results.
