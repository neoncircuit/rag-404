# Notes — p5-web-results

- `tests/fixtures/evals.json` in the frontend is made by the real API from `tests/eval_fakes.py`. `tests/test_web_fixtures.py` fails when they differ.
- The request code of `lib/documents-api.ts` moved to `lib/request.ts`, because both use it.
- Each request reads all results files again. With four files of about 100 KB this is not noticeable; hundreds of runs would need a cache.
