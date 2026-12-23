import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiResult } from "./request";

/** A value from the server. A failed read is never shown as an empty value. */
export type ReadState<T> = { state: "loading" } | { state: "failed"; message: string } | { state: "ready"; value: T };

/**
 * Read a value when a component appears, and again when asked.
 *
 * @param load - Reads the value. Must be the same function each time.
 * @param trigger - A change of this value reads again.
 * @returns The value, a way to read it again, and a way to replace it with a newer one.
 */
export function useRead<T>(load: () => Promise<ApiResult<T>>, trigger: unknown = null) {
  const [read, setRead] = useState<ReadState<T>>({ state: "loading" });
  const last = useRef(0);

  const reload = useCallback(async () => {
    const number = ++last.current;
    const result = await load();
    if (number !== last.current) return; // Something newer is known
    setRead(result.ok ? { state: "ready", value: result.value } : { state: "failed", message: result.error.message });
  }, [load]);

  const replace = useCallback((value: T) => {
    last.current += 1;
    setRead({ state: "ready", value });
  }, []);

  useEffect(() => {
    const start = async () => {
      await reload();
    };
    void start();
  }, [reload, trigger]);

  return { read, reload, replace };
}
