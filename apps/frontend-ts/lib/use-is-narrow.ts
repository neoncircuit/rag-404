import { useSyncExternalStore } from "react";

const WIDE_PX = 1024; // Same as `lg` in Tailwind

function subscribe(listener: () => void): () => void {
  window.addEventListener("resize", listener);
  return () => window.removeEventListener("resize", listener);
}

/** Whether there is no room for the side panel next to the conversation. */
export function useIsNarrow(): boolean {
  return useSyncExternalStore(subscribe, () => window.innerWidth < WIDE_PX, () => false);
}
