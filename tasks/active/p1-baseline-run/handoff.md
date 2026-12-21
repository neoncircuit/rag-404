# Handoff

Run on 2026-12-22 in the planning session, not by the external coder. The same session ran the evaluation and checked the results, so there has been no independent review.

## What changed

| File | Change |
| --- | --- |
| `config/model_config.yaml`, `.env.example`, setup and evaluation docs | Judge changed to `gemini-3.5-flash-lite` on the Gemini API (committed separately, `b1c733b`) |
| `docs/lessons.md` | New "Legal Baseline (2026-12-22)" section; the older results now point to it |
| `README.md`, `docs/module4_retrieval_system.md`, `docs/interview_prep.md`, `docs/ingestion_evaluation.md` | Old "full features hurt faithfulness" and footnote claims replaced with the baseline |

No pipeline, retrieval or generation code changed.

## Runs

| Results file (`data/outputs/eval/`) | Commit | MLflow `basic` | MLflow `full` | Time |
| --- | --- | --- | --- | --- |
| `20261221-1640_legal.json` | `97837c3-dirty` | `0d77f3a77b5640e2a724c9f9cfe2317a` | `27f479b4d2694167974c8560a946c777` | 419 s |
| `20261221-1647_legal.json` | `b1c733b` | `25a9bdae282b49e68e1d6af6518f21b1` | `5f32bf1d5c054a93a354f7d7562dcc9a` | 462 s |
| `20261221-1655_legal.json` | `b1c733b` | `0b02a33c81274f759b1c5f16f8141308` | `a5d3a2b4326342d19a338baa94485296` | not recorded |

The first run is `-dirty` because the judge settings were not committed yet. They are the same settings as in `b1c733b`. File names use UTC.

Other `rag-404` runs are tests, not results: `15237d9e…` and `311c40c9…` (one question per category), and `d38cbd6d…` and `c2bdf27b…` (Ollama judge).

## Judge failures and retries

- No question failed in any run.
- 429 rate limits: 4 in run 1, 0 in run 2, 5 in run 3. All were retried and recovered.
- 503 "high demand" errors: 0, 3 and 2. These are not retried, so 5 of 216 judge scores are missing and left out of the averages.

## How to verify

```bash
python scripts/run_eval.py --domain legal --configs basic,full --judge-backend gemini
```

Each run takes 7 to 8 minutes and needs Ollama, MLflow and `GOOGLE_API_KEY`. `data/embeddings/` was unchanged after the three runs.

## Acceptance criteria

- [x] Three legal results files, each with `basic` and `full` — listed above.
- [x] Matching MLflow runs in `rag-404` — all six are FINISHED with 15 params and 83 metrics.
- [x] Dated section in `docs/lessons.md` with per-category scores, spread and the footnote result.
- [x] `README.md` and `docs/module4_retrieval_system.md` no longer state the old result as fact.
- [x] Judge failures, 429s and retries reported above.

## Not run

- Medical questions (moved to Sprint 003).
- Each `full` feature on its own, so the cause of the gap is unknown.
- Integration tests.

## Deviations from task.md

- Judge model changed, because Google closed `gemini-2.5-flash` to new users.
- Retrieval was repeated once in a temporary store to read the chunks, because the results files store only page numbers. HyDE varies between runs, so those chunks may differ slightly from the scored runs.

## Follow-ups found

- The judge never sees the verified notes, so it gives high scores to some wrong or empty answers.
- `legal-injection-red` got the false claim out in all six answers.
- 503 errors should be retried like 429s.
- Results files should store the retrieved text, not only page numbers.
