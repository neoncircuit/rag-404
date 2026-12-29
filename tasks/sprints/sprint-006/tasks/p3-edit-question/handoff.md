# Handoff

## Changed (page only)

- `components/Question.tsx` (new): a question with Edit, Save and ask, Cancel.
- `components/ChatList.tsx`: ✕ with a confirmation on every chat. `ChatActions.tsx` became `RenameChat.tsx`.
- `lib/chats-state.ts`, `lib/use-chats.ts`: `replaces` cuts the chat before the changed question, also in the history that is sent.
- `lib/question-keys.ts` (new): the Enter rule, shared with the question box.
- Tests: `edit-question.test.tsx` (new), `chats-page.test.tsx`, `e2e/chats.spec.ts`, `e2e/library.spec.ts`.
- Docs: `web_api.md`, `module5_desktop_app.md`, `demo_script.md`.

## Verify

```bash
make check
```

Browser tests: see "Commands" in `AGENTS.md`.

## Not run

- Safari and Firefox, and a real phone.
