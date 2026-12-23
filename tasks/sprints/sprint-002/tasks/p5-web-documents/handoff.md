# Handoff — p5-web-documents

## What changed

| File | Change |
| --- | --- |
| `lib/documents-api.ts` | Requests for list, preview, add and delete; every reply is checked |
| `lib/chosen-files.ts` | File states, type and size check, texts |
| `lib/use-documents.ts` | Stored list, queue, one job at a time |
| `components/Documents.tsx`, `ChosenFiles.tsx`, `StoredDocuments.tsx`, `ActionButton.tsx` | The section |
| `app/page.tsx`, `QuestionBox.tsx`, `Answer.tsx`, `StatusLine.tsx`, `lib/use-status.ts`, `lib/api.ts` | Chat and documents block each other; upload limits from the server; new texts |
| `app/globals.css` | A focused element is not hidden behind the question box |
| `e2e/documents.spec.ts`, `playwright.config.ts`, `tests/serve_fake_page.py` | Browser tests with a fake store, one worker |
| `README.md`, `AGENTS.md`, `docs/setup_guide.md`, `docs/module5_desktop_app.md` | What Streamlit is still needed for |

No change in `src/` or `api/`. No new dependency.

## Not run

- Firefox and Safari. Not moving the reader when the list changes relies on the browser's scroll anchoring; tested in Chromium only.
- A real screen reader. The announcements and the focus are tested, not heard.
- Docker.

## Deviations from task.md

- After "busy", the queue stops and all unsent files go back to "Ready", because every other file would get the same reply.
- The file over 10 MB went through the live page's server on trial ports (8416 and 8417), not through `make dev` itself, so that the real document store stayed untouched. Same page server and settings.
