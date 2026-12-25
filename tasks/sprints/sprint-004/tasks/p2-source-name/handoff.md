# Handoff: p2-source-name

## Changed

- `src/rag/retriever.py`: `format_context(numbered=True)` no longer adds `(Source: ...)`. Used by both question paths and by `PromptChainer`.
- Tests: new `test_context_without_paths.py`; `test_retriever.py` expects the new format.
- Docs: `demo_script.md` (known limit removed), `lessons.md`. Backlog line removed, sprint list and decision added.
- Separate commit: `test_prepare_demo.py::test_app_that_is_not_running` failed on Windows in CI for `9311ea6` and `faa057a`. The test ran out of real time; the script itself was right. Shown here with a slowed connection: failed before, passes now. Windows itself is only confirmed by the next CI run.

No new dependencies.

## Run

- `make check`, and the real trials in `notes.md`.

## Not run

- A new evaluation with a judge, and the `full` configuration. Its prompt loses the same line.
- llama.cpp and Docker. `pnpm e2e`: no page code changed.

## Known effect

- With several documents in one collection, the model cannot tell from the prompt which file a passage is from. In the web app it only saw random temporary names before, so nothing is lost there. Scripts that add files directly did give it the real path.
