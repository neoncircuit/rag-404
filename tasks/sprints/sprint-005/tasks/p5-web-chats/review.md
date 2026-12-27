# Review: Chat dashboard with several chats

**Verdict:** PASS

Written by the same session that wrote the code, so it is no independent opinion.

Found and fixed while checking:

1. The field for renaming did not get the keyboard focus.
2. In Compare, the two answers were not level when the side panel was open.
3. `app/page.tsx` had 221 lines (rule 13). Split, now 205.

Accepted:

- If a chat is chosen in the short moment while another collection is being opened under Documents, the page may show a new chat instead. No text gets mixed.
- Text that was typed but not sent stays in the box when another chat is opened.
- A collection that is deleted and created again under the same name counts as the same one for older chats.
