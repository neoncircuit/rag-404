# Review

**Verdict: PASS** after the fixes below, made by the reviewer at James's request ("review and fix").

As handed over it worked and met most criteria. The gaps were in tests, documentation and one needless fallback.

## Findings (all fixed)

1. `query_stream()` lost its documentation: the argument list had moved to a private method.
2. The private method accepted a missing stream and quietly created a throwaway one, which would have hidden a lost result. The stream is now required, and the defaults are no longer written twice.
3. `sources` had no element type (hard rule 9), and docstrings did not follow the project style.
4. Tests did not check what the handoff claimed: nothing asserted that sources are set at the first token, and parity was tested only for a failing check.
5. The Streamlit test searched the source code for text. It now runs the real page with a fake pipeline and checks the answer, source and warning.
6. A stream whose model fails halfway had no test. It now does.
7. `docs/lessons.md` wrongly said `query_stream()` cannot use `with`. Replaced with the one-thread rule that `p5-api` needs.

Outside the task's file list: `docs/lessons.md`.

## Verified

- `python scripts/check.py`: exit 0.
- Breaking the code on purpose in three ways made the tests fail each time: validation starting as passed, sources never set, and `close()` doing nothing.
- Real Ollama: after closing a stream early, GPU use fell from 81% to 0 and the next question ran normally. Run before the fixes; the closing path is unchanged in behaviour and covered by tests.
- `src/rag/pipeline.py` is 784 lines.

## Found outside this task

- **Layer 4 wrongly flags short questions.** The topic check compares words with punctuation attached, so "plaintiff?" never matches "plaintiff". 2 of 20 questions on the legal article were flagged ("Who was the plaintiff?", "What was the court's ruling?"), while all three injection questions passed. Added to the sprint as `p5-output-check`, before the chat page.

## Residual risk

- A stream closed early is recorded in MLflow as a failed run.
- No llama.cpp model was tested; its streaming code has the same shape as Ollama's.
