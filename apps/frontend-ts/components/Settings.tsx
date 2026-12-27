import type { ReactNode } from "react";
import { type ApiSettings, type ApiStatus, RANGE_NAMES, type RangeName } from "../lib/api";
import type { ChangedSettings } from "../lib/use-choices";
import type { UseJobResult } from "../lib/use-job";
import { ActionButton } from "./ActionButton";
import { ModelChoice } from "./ModelChoice";

/** Properties of {@link Settings}. */
export interface SettingsProps {
  ranges: ApiSettings["ranges"];
  changed: ChangedSettings;
  status: ApiStatus | null | undefined;
  jobs: UseJobResult;
  onChange: (changed: ChangedSettings) => void;
  /** Choices that are not sent as numbers, shown first. */
  children?: ReactNode;
}

const TEXTS: Record<RangeName, { label: string; hint: string; step: number; digits: number }> = {
  temperature: { label: "Temperature", hint: "Low values keep to the text, high values vary more.", step: 0.1, digits: 1 },
  max_tokens: { label: "Longest answer", hint: "In tokens. A token is about three quarters of a word.", step: 64, digits: 0 },
  n_results: { label: "Text parts per question", hint: "How many parts of your documents the model gets to read.", step: 1, digits: 0 },
  min_confidence: { label: "Least match", hint: "Parts that match the question less are not used. If none is left, the question is refused.", step: 0.05, digits: 2 },
};

function describeMemory(status: ApiStatus | null | undefined): string {
  const parts = [];
  if (status?.ram) parts.push(`Memory: ${status.ram.available_gb.toFixed(1)} of ${status.ram.total_gb.toFixed(1)} GB free`);
  if (status?.gpu) parts.push(`Graphics memory: ${(status.gpu.free_mb / 1024).toFixed(1)} of ${(status.gpu.total_mb / 1024).toFixed(1)} GB free`);
  return parts.join(" · ");
}

/** Part of the side panel for the model and the number settings. They last until the page is closed. */
export function Settings({ ranges, changed, status, jobs, onChange, children }: SettingsProps) {
  const memory = describeMemory(status);
  const change = (name: RangeName, value: number) => {
    const { [name]: _old, ...others } = changed;
    onChange(value === ranges[name].default ? others : { ...others, [name]: value });
  };

  return (
    <section aria-label="Settings" className="space-y-4 py-4 text-sm wrap-anywhere">
      <h2 className="font-medium">Settings</h2>
      {children}
      <ModelChoice jobs={jobs} used={status?.model ?? null} />
      {memory && <p className="text-muted">{memory}</p>}
      <div className="grid gap-x-8 gap-y-4 sm:max-lg:grid-cols-2">
        {RANGE_NAMES.map((name) => {
          const { label, hint, step, digits } = TEXTS[name];
          const value = changed[name] ?? ranges[name].default;
          return (
            <div key={name}>
              <div className="flex justify-between gap-2">
                <label htmlFor={`set-${name}`} className="font-medium">{label}</label>
                <output htmlFor={`set-${name}`} className="tabular-nums">{value.toFixed(digits)}</output>
              </div>
              <input
                id={`set-${name}`}
                type="range"
                min={ranges[name].min}
                max={ranges[name].max}
                step={step}
                value={value}
                aria-describedby={`hint-${name}`}
                onChange={(event) => change(name, Number(event.currentTarget.value))}
                className="w-full accent-accent"
              />
              <p id={`hint-${name}`} className="text-muted">{hint}</p>
            </div>
          );
        })}
      </div>
      <ActionButton isOff={Object.keys(changed).length === 0} onClick={() => onChange({})}>Back to the defaults</ActionButton>
    </section>
  );
}
