# Handoff

## Changed (page only)

- `lib/speech.ts` (new): text for speech, choice of the voice, speaking and stopping.
- `components/ReadAloud.tsx` (new), shown by `Answer.tsx` under finished answers, summaries and both sides of Compare.
- `app/page.tsx`: ends speech when the chat is no longer on the screen.
- Tests: `read-aloud.test.tsx`, `fake-speech.ts`, `e2e/read-aloud.spec.ts` (new).
- Docs: `privacy.md`, `module5_desktop_app.md`.

## Verify

```bash
make check
```

## Not run

- Real speech. The test browser has no voices, so all tests use a stand-in for the speech function.
