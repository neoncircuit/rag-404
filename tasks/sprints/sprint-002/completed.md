# Sprint `sprint-002` — Completed Work

Chronological log of everything actually finished. The corresponding task folders
live in `tasks/` beside this file.

| Date | Task | What shipped | Verified by |
| --- | --- | --- | --- |
| 2026-12-22 | p5-web-rules | Project rules allow the web app; page and API contract in `docs/web_api.md` | `python scripts/check.py` exit 0; approved by James |
| 2026-12-22 | p5-stream-result | Each streamed answer holds its own sources, refusal and safety result | `python scripts/check.py` exit 0 (515 passed); early close checked on real Ollama; reviewer PASS after fixes |
| 2026-12-22 | p5-output-check | Layer 4 no longer flags ordinary short questions as off-topic | `python scripts/check.py` exit 0 (523 passed); 96 saved answers re-checked; reviewer PASS after fixes |
| 2026-12-22 | p5-api-chat | Local API for chat and status on `127.0.0.1:8404` | `python scripts/check.py` exit 0 (596 passed); live run with Ollama; reviewer PASS after fixes |
| 2026-12-22 | p5-web-base | Frontend project in `apps/frontend-ts/` and a checked reader for the answer stream | `pnpm test` (19 passed) and `python scripts/check.py` exit 0; run against the real API with a fake pipeline; reviewer PASS after fixes |
| 2026-12-23 | p5-web-chat | Chat screen with sources, warnings, disclaimers, Stop and New chat | `pnpm test` (56 passed) and `python scripts/check.py` exit 0; headless browser run with a fake pipeline; reviewer PASS after fixes |
| 2026-12-23 | p5-web-serve | The API serves the chat page, with a strict security policy and browser tests | `pnpm e2e` (4 passed) and `python scripts/check.py` exit 0; run with qwen2.5:7b and the 1994 judgment; reviewer PASS after fixes |
| 2026-12-23 | p5-refusal-history | A refused question no longer blocks the questions after it | `python scripts/check.py` exits 0 (627 passed); chats with qwen2.5:7b before and after; PASS by the session that wrote it |
| 2026-12-23 | p5-backend-move | All Python code in `apps/backend-py/` with its own `.venv`; also fixed Streamlit failing when several tabs open at once | `make check` exits 0 (636 passed), `pnpm e2e` (4 passed), healthy Docker container; run with qwen2.5:7b and the 1994 judgment; reviewer PASS after fixes |
| 2026-12-23 | p5-dev-commands | `./run.sh`, `make dev` and Docker start the web app, CI checks the frontend; also stopped model loading from contacting Hugging Face | `check.py` exits 0 (650 passed), `pnpm test` (59 passed), `pnpm e2e` (4 passed), healthy Docker container; connection log shows only Ollama; reviewer PASS after fixes |
| 2026-12-23 | p5-web-theme | Night shift look and four more colour schemes, each in light, dark and system mode; the browser remembers only the look | `make check` exits 0 (650 Python and 139 frontend tests), `pnpm e2e` (6 passed); all ten looks viewed at two widths in Chromium; reviewer PASS after fixes |
| 2026-12-23 | p5-api-documents | The API can preview, add, list and delete documents; one file is one document, and hybrid search no longer finds deleted ones | `check.py` exits 0 (707 passed), `pnpm test` (139 passed), `pnpm e2e` (6 passed); run with qwen2.5:7b and the 1994 judgment on a temporary store; reviewer PASS after fixes |
| 2026-12-23 | p5-web-documents | Documents can be previewed, added, listed and deleted in the web page; Streamlit is only needed for summaries, collections and model choice | `check.py` exits 0 (707 passed), `pnpm test` (172 passed), `pnpm e2e` (10 passed); run in Chromium with qwen2.5:7b and the 1994 judgment on a temporary store; PASS, built and reviewed in the same session |
| 2026-12-23 | p5-web-results | Results view in the web page: basic and full per category, with sample counts, judge, code version and warnings about weak runs | `check.py` exits 0 (722 passed), `pnpm test` (183 passed), `pnpm e2e` (12 passed); all 102 values of the four real runs recalculated and equal; PASS, built and reviewed in the same session |
| 2026-12-24 | p5-api-library | Whole-document summaries through all four safety layers, with progress; collections and model choice through the API; Ollama cloud models blocked | `check.py` exits 0 (768 passed), `pnpm test` (183 passed), `pnpm e2e` (12 passed); real trial with `qwen2.5:7b` on 251 chunks; PASS, built and reviewed in the same session |
| 2026-12-24 | p5-web-library | Summaries with progress, collections, model choice and answer settings in the web page; only the evaluation panel stays out, on purpose | `check.py` exits 0 (774 passed), `pnpm test` (201 passed), `pnpm e2e` (15 passed); real trial in Chromium with `qwen2.5:7b` and `llama3.2:3b` on 118 chunks in a temporary store; PASS, built and reviewed in the same session |
| 2026-12-24 | p5-retire-streamlit | The web page is the only user interface; Streamlit app, dependency, launch options, container service and docs removed after a feature checklist | `check.py` exits 0 (766 passed), `pnpm test` (203 passed), `pnpm e2e` (15 passed), all with the Streamlit-only packages hidden; `./run.sh` and `--dev` started; real question with `qwen2.5:7b`; PASS, built and reviewed in the same session |
| 2026-12-24 | p5-collection-guard | Questions, summaries, uploads and deletions are refused when another collection is open than the page shows; the page gets ready when Ollama starts after the app | `check.py` exits 0 (782 passed), `pnpm test` (204 passed), `pnpm e2e` (16 passed); real trial with `qwen2.5:7b`, a late Ollama and an API restart; PASS, built and reviewed in the same session |
| 2026-12-24 | p5-test-logs | Test runs no longer write to the real audit log and app log | `check.py` exits 0 (784 passed); same checksums of both logs before and after; PASS, built and reviewed in the same session |

## Not Completed

Anything started but not finished, with the reason. Carried-over items should appear
in the next sprint.

- <task-slug> — <reason>
