import { useEffect, useState } from "react";
import { type ApiStatus, getStatus } from "./api";

const RETRY_MS = 5000;

/**
 * Follow the state of the server.
 *
 * Reads it at the start and after each answer or document job, and keeps asking only while something is wrong.
 *
 * @param isBusy - Whether an answer is being written or a document job runs.
 * @returns The status, null when the server is unreachable, or undefined before the first reply.
 */
export function useStatus(isBusy: boolean): ApiStatus | null | undefined {
  const [status, setStatus] = useState<ApiStatus | null | undefined>(undefined);
  const shouldRetry = status === null || status?.ready === false;

  useEffect(() => {
    if (isBusy) return;
    const controller = new AbortController();
    const read = async () => {
      const next = await getStatus(controller.signal);
      if (!controller.signal.aborted) setStatus(next);
    };
    void read();
    const timer = shouldRetry ? setInterval(() => void read(), RETRY_MS) : undefined;
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [isBusy, shouldRetry]);

  return status;
}
