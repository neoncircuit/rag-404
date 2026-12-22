# Coder notes

- Fixture files were generated from `make_client(FakeServices(...)).post(...)`, not written by hand. The answer fixture uses `good_answer`; the refusal fixture uses a small `AnswerStream` script that sets `low_confidence`.
- `streamChat` and `chat-events.ts` were not edited.
- The existing stream reader already uses `event:` for the event name and JSON `data:` for payload fields.
- Chat state excludes stopped, failed and empty answers from history.
- A generation ref prevents stale stream events after Stop, Clear or unmount.
- Component tests fake only `fetch` and use `fireEvent`.
- The static page has no real-server/browser verification in this task and should not be claimed.
