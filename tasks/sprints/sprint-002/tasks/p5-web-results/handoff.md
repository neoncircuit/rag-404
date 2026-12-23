# Handoff — p5-web-results

## What changed

| File | Change |
| --- | --- |
| `api/eval_files.py`, `api/evals.py`, `api/main.py` | Read-only results endpoints |
| `lib/evals-api.ts`, `lib/use-evals.ts`, `lib/eval-view.ts` | Requests with checks, chosen run, texts and warnings |
| `components/Results.tsx`, `ResultsTable.tsx` | The view |
| `app/page.tsx`, `lib/use-follow.ts` | Chat and Results; the chat is only hidden and keeps the reader's place. "New chat" moved next to the domain |
| `lib/request.ts` | Shared request code, moved out of `lib/documents-api.ts` |
| Tests | `test_api_evals.py`, `eval_fakes.py`, `test_web_fixtures.py`, `results-page.test.tsx`, `results.spec.ts` |
| Docs | `docs/web_api.md`, `docs/evaluation.md`, `docs/architecture.md`, `README.md` |

No change to the evaluation, `src/` or the results files. No new dependency.

## Not run

- Firefox, Safari, a real screen reader, Docker (Compose mounts `data/`, so the results should be there).

## Deviations from task.md

- None.
