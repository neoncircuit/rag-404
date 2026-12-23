# Notes: p5-web-library

- **Shared job:** `lib/use-job.ts` holds the one running job. Documents, collections and models all use it.
- **Earlier messages:** `useChat().forget()` marks the conversation as not to be sent. The page calls it after opening a collection, and when the status names another collection than before.
- **Bug found while building:** the status is read after the switch, so an answer given in between was forgotten too. The page now remembers the name at the switch. The test for it fails without that line.
- **Bug found by the browser test:** a collection name of 63 characters made the page scroll sideways at 360 px. The status line now wraps.
- **409:** `lib/request.ts` took every 409 for "busy". It now reads the code, so `exists` and `in_use` keep their own text.
- **Text parts:** `GET /api/settings` names the limit of safety layer 2 as the highest value. `POST /api/chat` still accepts up to 20.

## For `p5-retire-streamlit`

- Checklist: the table in `task.md`, plus chat, upload, preview, list and delete from the earlier tasks.
- Left out on purpose: the evaluation panel (`docs/web_api.md`, ground rule 7).
