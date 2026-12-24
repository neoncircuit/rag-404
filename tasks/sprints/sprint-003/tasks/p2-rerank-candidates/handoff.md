# Handoff: p2-rerank-candidates

## Changed

- `CrossEncoderReranker.candidate_count()`: both question paths fetch that many chunks when re-ranking is on.
- If the model cannot load, the first `n_results` chunks are kept, not all candidates.
- Evaluation results record `rerank_candidates`; the results page shows "reranking of 20".
- `pipeline.py` has 728 lines (4 more, limit 732). No new dependencies.

## Run

- `make check` and `pnpm e2e` pass; three evaluation runs, see `notes.md`.

## Not run

- Medical questions, other documents, a computer without a GPU.
- The Gemini judge: the correctness scores in `docs/lessons.md` are from before this change.
