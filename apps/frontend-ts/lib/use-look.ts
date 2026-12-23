"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import {
  applyLook,
  DEFAULT_LOOK,
  isMode,
  isScheme,
  type Look,
  type Mode,
  readLook,
  saveLook,
  type Scheme,
} from "./look";

/** Current look and the two changes the header can make. */
export interface UseLookResult {
  look: Look;
  setScheme: (scheme: Scheme) => void;
  setMode: (mode: Mode) => void;
}

interface LookStore {
  getSnapshot: () => Look;
  getServerSnapshot: () => Look;
  subscribe: (listener: () => void) => () => void;
  setScheme: (scheme: Scheme) => void;
  setMode: (mode: Mode) => void;
}

const SERVER_LOOK: Look = { ...DEFAULT_LOOK };

function createLookStore(): LookStore {
  let current = readLook();
  const listeners = new Set<() => void>();

  const update = (next: Look) => {
    current = next;
    applyLook(document.documentElement, next);
    saveLook(next);
    for (const listener of listeners) listener();
  };

  return {
    getSnapshot: () => current,
    getServerSnapshot: () => SERVER_LOOK,
    subscribe: (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    setScheme: (scheme) => {
      if (isScheme(scheme)) update({ ...current, scheme });
    },
    setMode: (mode) => {
      if (isMode(mode)) update({ ...current, mode });
    },
  };
}

/**
 * Keep the look in state and on `<html>`, and save every change.
 *
 * The inline script in the layout has already applied the saved look before
 * this runs; this picks it up into the selects and handles later changes.
 *
 * @returns The current look and its setters.
 */
export function useLook(): UseLookResult {
  const [store] = useState(createLookStore);
  const look = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getServerSnapshot);

  useEffect(() => {
    if (look !== SERVER_LOOK) applyLook(document.documentElement, look);
  }, [look]);

  return { look, setScheme: store.setScheme, setMode: store.setMode };
}
