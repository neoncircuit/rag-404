import { useState } from "react";
import { listModels, switchModel } from "../lib/library-api";
import type { UseJobResult } from "../lib/use-job";
import { useRead } from "../lib/use-read";
import { ActionButton } from "./ActionButton";
import { ReadProblem } from "./ReadProblem";

/** Properties of {@link ModelChoice}. */
export interface ModelChoiceProps {
  jobs: UseJobResult;
  /** Name from the server status. A change reads the list again. */
  used: string | null;
}

/** Choose the language model. Only models that are installed are offered. */
export function ModelChoice({ jobs, used }: ModelChoiceProps) {
  const { read, reload, replace } = useRead(listModels, used);
  const [picked, setPicked] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ text: string; isError: boolean } | null>(null);
  if (read.state === "loading") return <p className="text-muted">Reading the models…</p>;
  if (read.state === "failed") return <ReadProblem onRetry={() => void reload()}>{`The models could not be read. ${read.message}`}</ReadProblem>;

  const { current, models } = read.value;
  const isInstalled = models.some(({ name }) => name === current);
  const chosen = picked ?? current;

  const change = () =>
    void jobs.run("model", async () => {
      setNotice(null);
      const result = await switchModel(chosen);
      if (result.ok) {
        replace({ current: result.value, models });
        setPicked(null);
        setNotice({ text: `${result.value} is used now. The first answer can take a minute or two, because the model has to load.`, isError: false });
      } else {
        setNotice({ text: `The model was not changed. ${result.error.message}`, isError: true });
        await reload();
      }
    });

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor="model" className="font-medium">Model</label>
        <select
          id="model"
          value={chosen}
          onChange={(event) => setPicked(event.currentTarget.value)}
          className="max-w-full rounded-look border border-control bg-surface px-2 py-1.5 text-text"
        >
          {!isInstalled && <option value={current}>{current} (not installed)</option>}
          {models.map(({ name, size_gb }) => <option key={name} value={name}>{name} · {size_gb.toFixed(1)} GB{name === current ? " (in use)" : ""}</option>)}
        </select>
        <ActionButton isOff={chosen === current || jobs.isBlocked} onClick={change}>Use this model</ActionButton>
      </div>
      {notice && <p role={notice.isError ? "alert" : "status"} className={notice.isError ? "text-error" : ""}>{notice.text}</p>}
    </div>
  );
}
