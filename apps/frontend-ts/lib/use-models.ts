import { useState } from "react";
import { listModels, type ModelList, switchModel } from "./library-api";
import type { UseJobResult } from "./use-job";
import { type ReadState, useRead } from "./use-read";

/** The installed models, and the way to use another one. */
export interface UseModelsResult {
  read: ReadState<ModelList>;
  reload: () => Promise<void>;
  /** Name of the model in use, or null while it is unknown. */
  current: string | null;
  /** Result of the last change, until the next question. */
  notice: { text: string; isError: boolean } | null;
  isBlocked: boolean;
  choose: (name: string) => void;
}

/**
 * Read the models and switch between them.
 *
 * @param jobs - A switch is a job, so nothing else runs meanwhile.
 * @param used - Name from the server status. A change reads the list again.
 * @param isAnswering - Whether an answer is being written, which makes the notice old.
 */
export function useModels(jobs: UseJobResult, used: string | null, isAnswering: boolean): UseModelsResult {
  const { read, reload, replace } = useRead(listModels, used);
  const [notice, setNotice] = useState<UseModelsResult["notice"]>(null);
  if (isAnswering && notice) setNotice(null);
  const current = read.state === "ready" ? read.value.current : used;

  const choose = (name: string) => {
    if (read.state !== "ready" || name === current) return;
    const { models } = read.value;
    void jobs.run("model", async () => {
      setNotice(null);
      const result = await switchModel(name);
      if (result.ok) {
        replace({ current: result.value, models });
        setNotice({ text: "The first answer takes longer, because the model has to load.", isError: false });
      } else {
        setNotice({ text: `The model was not changed. ${result.error.message}`, isError: true });
        await reload();
      }
    });
  };

  return { read, reload, current, notice, isBlocked: jobs.isBlocked, choose };
}
