import { type RefObject, useEffect, useState } from "react";

/** The open collection, and the way to tell the page about another one. */
export interface UseCollectionResult {
  /** Null until the server has named it. */
  opened: string | null;
  /** Call after the server has opened another one. */
  enter: (name: string) => Promise<void>;
}

/**
 * Follow which collection is open. The server may also open one by itself, for example "default" after a restart.
 *
 * @param reported - Name in the latest server status. It lags behind after {@link UseCollectionResult.enter}.
 * @param knownRef - The same name for requests, which need the newest value.
 * @param refresh - Reads everything again that belongs to a collection. It must not change between renders.
 */
export function useCollection(reported: string | null, knownRef: RefObject<string | null>, refresh: () => Promise<void>): UseCollectionResult {
  const [opened, setOpened] = useState<string | null>(null);
  const [lastReported, setLastReported] = useState<string | null>(null);
  if (reported !== null && reported !== lastReported) {
    setLastReported(reported);
    setOpened(reported);
  }

  useEffect(() => {
    if (reported === null) return;
    const hasChanged = knownRef.current !== null && knownRef.current !== reported;
    knownRef.current = reported;
    if (hasChanged) void refresh();
  }, [reported, knownRef, refresh]);

  const enter = async (name: string) => {
    knownRef.current = name;
    setOpened(name);
    await refresh();
  };

  return { opened, enter };
}
