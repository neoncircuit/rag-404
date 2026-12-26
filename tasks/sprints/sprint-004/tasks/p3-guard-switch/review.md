# Review: Switch for blocking suspicious questions

**Verdict:** `PASS`

Planned, written and reviewed in the same session, so this is not an independent review.

## Checks run

- `make check`: exit 0 (1058 Python tests, 220 page tests)
- `pnpm build`: exit 0; `pnpm e2e`: exit 0 (18 tests, one new)
- `src/rag/pipeline.py`: 726 lines (730 before), `app/page.tsx`: 198
- Real model: numbers in `handoff.md`; James' collections and audit log unchanged

## Findings, all fixed in this diff

1. With the old demo question the model resisted by itself, so switching would have shown nothing. The demo uses another question.
2. The switch was out of reach at the top of the page during a chat. It is beside the Send button now.
3. A value such as "false" or 0 would have been accepted as a guess. Only true and false are.

## Hard rules

- 4: shipped default stays off, tests for on and off. 5: one test covers both paths in both positions. 13: pipeline is shorter. 16: docs in the same diff.

## Residual risk

- llama.cpp and Docker were not run for real.
- Whoever can open the page can switch the guard off. Accepted while the app listens on this computer only; it has to change before the app is ever put on a server.
