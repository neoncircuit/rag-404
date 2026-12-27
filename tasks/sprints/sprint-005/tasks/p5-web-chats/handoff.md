# Handoff: Chat dashboard with several chats

## What changed

- `lib/chats-state.ts`, `lib/use-chats.ts` (was `use-chat.ts`): several chats, each with its collection. `lib/use-collection.ts`: which collection is open.
- `components/Sidebar.tsx`, `ChatList.tsx`, `ChatActions.tsx`, `TopBar.tsx`, `Elsewhere.tsx`. `Documents` and `Settings` lost their own open/close buttons.
- `app/page.tsx` split: choices to `lib/use-choices.ts`, texts to `lib/wait-reasons.ts`.
- Docs and demo script name the new places. No change to `api/` or `src/`, no dependency.

## Checks run

- `make check`, `pnpm build`, `pnpm e2e`: exit 0.
- All demo steps in Chromium on `qwen2.5:7b` with a temporary store: as in `docs/demo_script.md`, no other host asked, no error in the page. The real store and audit log were not touched. The questions were moved to the right side after this walk; that was looked at with the fake server only.

## Not run

- A real phone, Safari or Firefox, a screen reader.
- The live page of `make dev`: same code, not opened.
