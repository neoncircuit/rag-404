import { useEffect, useState } from "react";
import { getRun, listRuns, type Run, type RunList } from "./evals-api";

/** Values and actions exposed to the results view. */
export interface UseEvalsResult {
  list: RunList | null;
  /** Name of the run in the select. */
  chosen: string | null;
  /** The chosen run, null while it is being read. */
  run: Run | null;
  error: string | null;
  choose: (name: string) => void;
  retry: () => void;
}

/** Read the evaluation runs, and the measures of the chosen one. The newest is chosen first. */
export function useEvals(): UseEvalsResult {
  const [list, setList] = useState<RunList | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [run, setRun] = useState<Run | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const chosen = picked ?? list?.runs[0]?.name ?? null;

  useEffect(() => {
    const controller = new AbortController();
    const read = async () => {
      const result = await listRuns(controller.signal);
      if (controller.signal.aborted) return;
      if (result.ok) setList(result.value);
      setListError(result.ok ? null : result.error.message);
    };
    void read();
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => {
    if (chosen === null) return;
    const controller = new AbortController();
    const read = async () => {
      const result = await getRun(chosen, controller.signal);
      if (controller.signal.aborted) return; // Another run was chosen
      setRun(result.ok ? result.value : null);
      setRunError(result.ok ? null : result.error.message);
    };
    void read();
    return () => controller.abort();
  }, [chosen, attempt]);

  return {
    list, chosen,
    error: listError ?? runError,
    run: run?.name === chosen ? run : null, // Never the numbers of one run under the name of another
    choose: setPicked,
    retry: () => setAttempt((count) => count + 1),
  };
}
