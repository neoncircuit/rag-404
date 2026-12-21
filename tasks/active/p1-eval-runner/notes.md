# Scratchpad & Notes

## Observations

- Initial test-first failure: no `src.eval.golden_set` module existed.
- Implemented golden loading, limit-by-category, result aggregation, isolated execution, and CLI.
- Each configuration uses `tempfile.TemporaryDirectory` and a distinct Chroma store.
- Smoke run used the Ollama judge and `qwen2.5:7b`.
- Smoke run did not use or modify `data/embeddings/`.

## Verification

- Focused runner tests: 10 passed.
- Combined runner/evaluator/golden tests: 27 passed.
- `python scripts/check.py`: 462 passed, 14 deselected, format/lint pass.
- CLI `--help`: exit 0.
- Missing medical golden file: CLI exit 1 before model loading.
- Legacy script grep: no matches under `src scripts tests docs AGENTS.md`.

## Smoke

- Command: `python scripts/run_eval.py --domain legal --configs basic,full --limit 1`
- Duration: 91.25 seconds.
- Exit: 0.
- JSON: `data/outputs/eval/20261221-1442_legal.json`
- `data/embeddings/` aggregate file hash before and after: `1c6c0f9ff0ff7c3c6380fb40cdf9aea9b36833ca6bf8e841cf37b5878a127f3f`

## Blockers / Questions

- None.
