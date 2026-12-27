import { useRef, useState } from "react";

/** What the server is doing besides answering. */
export type Job = "add" | "preview" | "delete" | "collection" | "model" | "type";

/** The running job, and the way to start one. */
export interface UseJobResult {
  job: Job | null;
  /** Whether nothing can be started now. */
  isBlocked: boolean;
  /** Does nothing while another job or an answer is running. */
  run: (kind: Job, work: () => Promise<void>) => Promise<void>;
}

/**
 * Run one job at a time, because the server does only one thing at a time.
 *
 * @param isAnswering - Whether an answer is being written.
 */
export function useJob(isAnswering: boolean): UseJobResult {
  const [job, setJob] = useState<Job | null>(null);
  const isWorking = useRef(false);

  const run = async (kind: Job, work: () => Promise<void>) => {
    if (isWorking.current || isAnswering) return;
    isWorking.current = true;
    setJob(kind);
    await work();
    isWorking.current = false;
    setJob(null);
  };

  return { job, isBlocked: isAnswering || job !== null, run };
}
