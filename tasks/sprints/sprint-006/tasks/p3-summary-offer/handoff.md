# Handoff

## Changed (page only)

- `lib/summary-request.ts` (new): notices a request for a whole summary.
- `lib/use-asking.ts` (new): sending, editing and the waiting question, taken out of `app/page.tsx`.
- `components/SummaryOffer.tsx` (new).
- Tests: `summary-offer.test.tsx`, `e2e/summary-offer.spec.ts`.
- Docs: `demo_questions.md`, `module5_desktop_app.md`, `lessons.md`.

## Verify

```bash
make check
```

## Not run

- The offer with several real documents. Only with a stand-in for the server.
