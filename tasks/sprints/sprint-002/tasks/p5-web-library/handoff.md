# Handoff: p5-web-library

## What changed

- Page: "Summarise" and "Delete all" for documents, collections in "Documents", and a new "Settings" section with model, memory and four number settings
- API: `GET /api/settings` limits `n_results` to what safety layer 2 passes on
- Docs: `docs/web_api.md`, `README.md`, `AGENTS.md`, `docs/setup_guide.md`, `docs/module5_desktop_app.md`
- No new dependencies

## Checks run

| Check | Result |
| --- | --- |
| `python apps/backend-py/scripts/check.py` | exit 0, 774 passed |
| `pnpm lint`, `pnpm typecheck`, `pnpm build` | exit 0 |
| `pnpm test` | 201 passed |
| `pnpm e2e` | 15 passed |

`make check` runs the first three rows; its parts were run one by one.

## Real trial

Built page in Chromium, real API on port 8416 with a temporary store, `qwen2.5:7b`, 12-page article (118 chunks):

- Summary in 12 sections, about 200 s including loading the model; progress shown
- The next question sent the summary along (2 earlier messages)
- After creating `client-b`: 0 earlier messages sent, and the question was refused, because the collection is empty
- Back in `default`, switched to `llama3.2:3b`: the first answer took 36 s
- No request to another address and no error in the browser console

## Not run

- llama.cpp models in the page; Firefox and Safari; a screen reader; Docker
- Quality of the summaries was read, not measured
