# Notes: p5-collection-guard

- The name travels in a header, not in the chat body, so questions, summaries, uploads and deletions use the same check. Adding a header also means a missing name stays valid for scripts.
- Loading a preview is not checked: it stores nothing and reads no collection.
- The page already sets the new name itself when it opens a collection, so a quick question after "Open" is not refused.
