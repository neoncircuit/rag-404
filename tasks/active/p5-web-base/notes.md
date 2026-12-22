# Coder notes

- Built the Next.js project by hand; no `create-next-app` was run.
- Used a streaming `TextDecoder` and an `\n\n` event-block buffer so chunks and UTF-8 boundaries do not affect event assembly.
- Kept JSON parsing behind runtime `isRecord`, field, array, finite-number, and string checks; no `any` or unchecked casts are used in the stream reader.
- Verified that an SSE `event: done` text line is just a non-`data:` line and does not terminate plain token text.
- The terminal cancellation test fixture initially closed the stream before cancellation. It was corrected to leave the stream open, making the cancellation observable through the stream's `cancel` callback.
- Next.js's build rewrote `tsconfig.json` to add `.next/dev/types/**/*.ts`; strict and `noUncheckedIndexedAccess` remain enabled.
