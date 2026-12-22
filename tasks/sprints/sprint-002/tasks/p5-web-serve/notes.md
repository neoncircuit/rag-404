# Coder notes

- Added one shared `LOW_CONFIDENCE_REFUSAL` constant outside `pipeline.py`; `pipeline.py` is shorter than its 784-line starting size.
- `script_hashes` uses `html.parser.HTMLParser` and hashes exact inline script text UTF-8, including non-ASCII and script text containing `<` and `&`.
- The catch-all page route was removed after tests showed it could turn `GET /api/chat` into 404 and hide the required 405. FastAPI's existing contract handlers now provide JSON 404/405 replies.
- Playwright's shared fixture rejects outside HTTP hosts, console errors and CSP violations.
- The fake browser server is intentionally in `tests/` and uses `PYTHONPATH=.`, with Playwright changing to the repo root before starting it.
- Both deliberate browser breaks were run and restored, followed by rebuild and browser rerun.
