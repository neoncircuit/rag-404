# Sprint `sprint-002` Retrospective

> Draft by Claude, 2026-12-24. James checks it and closes the sprint.

**Dates:** 2026-12-22 → 2026-12-24
**Goal:** The project can be shown to an interviewer in a browser, still fully offline.
**Outcome:** `completed`

## Results

| Task | Status | Note |
| --- | --- | --- |
| p5-web-rules | done | Project rules allow the web app; page and API contract in `docs/web_api.md` |
| p5-stream-result | done | Each streamed answer holds its own sources, refusal and safety result |
| p5-output-check | done | Layer 4 no longer flags ordinary short questions as off-topic |
| p5-api-chat | done | Local API for chat and status on `127.0.0.1:8404` |
| p5-web-base | done | Frontend project in `apps/frontend-ts/` and a checked reader for the answer stream |
| p5-web-chat | done | Chat screen with sources, warnings, disclaimers, Stop and New chat |
| p5-web-serve | done | The API serves the chat page, with a strict security policy and browser tests |
| p5-refusal-history | done | A refused question no longer blocks the questions after it |
| p5-backend-move | done | All Python code in `apps/backend-py/` with its own `.venv`; also fixed Streamlit failing when several tabs open at once |
| p5-dev-commands | done | `./run.sh`, `make dev` and Docker start the web app, CI checks the frontend; also stopped model loading from contacting Hugging Face |
| p5-web-theme | done | Night shift look and four more colour schemes, each in light, dark and system mode; the browser remembers only the look |
| p5-api-documents | done | The API can preview, add, list and delete documents; one file is one document, and hybrid search no longer finds deleted ones |
| p5-web-documents | done | Documents can be previewed, added, listed and deleted in the web page; Streamlit is only needed for summaries, collections and model choice |
| p5-web-results | done | Results view in the web page: basic and full per category, with sample counts, judge, code version and warnings about weak runs |
| p5-api-library | done | Whole-document summaries through all four safety layers, with progress; collections and model choice through the API; Ollama cloud models blocked |
| p5-web-library | done | Summaries with progress, collections, model choice and answer settings in the web page; only the evaluation panel stays out, on purpose |
| p5-retire-streamlit | done | The web page is the only user interface; Streamlit app, dependency, launch options, container service and docs removed after a feature checklist |
| p5-collection-guard | done | Nothing happens in another collection than the page shows; the page gets ready when Ollama starts late |
| p5-test-logs | done | Test events no longer reach the real logs |

## What Went Well

- The demo checkpoint (`p5-web-serve`) came first, so there was something to show from the second day.
- Running the real model after the tests found bugs that no test had, for example a refused question that blocked later ones.
- A written contract (`docs/web_api.md`) let the API and the page be built in separate tasks.

## What Could Be Improved

- `p5-refusal-history` and everything from `p5-web-documents` on were planned, built and reviewed in one session. The reviews say so, but nobody independent has read that code.
- Several tasks were too large as planned and were split during the sprint.
- Some risks were only written down in reviews and closed much later, for example the wrong collection after a restart.
- The Python tests wrote into the real security audit log until the last day (fixed in `p5-test-logs`).

## Lessons Learned

- Tests of a format must use what the other side really sends → distilled to `docs/lessons.md` (Web App)
- Test a limit by going past it → distilled to `docs/lessons.md` (Web App)
- Try a whole conversation with the real model → distilled to `docs/lessons.md` (Web App)
- The page must say what it acts on → distilled to `docs/lessons.md` (Web App)
- Next.js and Hugging Face contact the internet by themselves → distilled to `docs/lessons.md` (Web App)

## Velocity

- Planned: 8 tasks
- Completed: 19 tasks. All 8 planned tasks are covered; three of them were split
- Completion: 100% of planned tasks
- Carried over to: none

## Scope Changes

- Split: `p5-api` (chat, documents, library), `p5-web-chat` (base, chat, serve) and `p5-web-documents` (documents, library).
- Added, bugs: `p5-output-check`, `p5-refusal-history`, `p5-collection-guard`, `p5-test-logs`.
- Added, wishes of James: `p5-backend-move`, `p5-web-theme`.
- Left out on purpose: the evaluation panel with its cloud judges.
- Not tested: llama.cpp in the page, Firefox, Safari, a screen reader. Summary quality was not measured.
