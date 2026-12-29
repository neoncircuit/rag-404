import type { ReactNode } from "react";
import type { TokenUsage } from "../lib/api-types";

/** Properties of {@link AnswerMetrics}. */
export interface AnswerMetricsProps {
  usage: TokenUsage;
  /** Left out when null, for example because it stands somewhere else. */
  latencyMs: number | null;
}

const NEARLY_FULL = 90;

const count = (tokens: number): string => tokens.toLocaleString("en");

function Figure({ label, unit, note, children }: { label: string; unit: string; note?: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="tabular-nums">
        <span className="text-lg font-medium">{children}</span> <span className="text-xs text-muted">{unit}</span>
        {note && <span className="block text-xs text-muted">{note}</span>}
      </dd>
    </div>
  );
}

function ContextBar({ used, size, isCut }: { used: number; size: number; isCut: boolean }) {
  const percent = Math.min(100, Math.round((used / size) * 100));
  const isTight = percent >= NEARLY_FULL;
  return (
    <div className="space-y-1">
      <p className="flex flex-wrap justify-between gap-x-3 text-xs text-muted">
        <span>Context window</span>
        <span className="tabular-nums">{`${count(used)} of ${count(size)} tokens · ${percent}%${isTight && !isCut ? " · nearly full" : ""}`}</span>
      </p>
      <div role="meter" aria-label="Context window" aria-valuemin={0} aria-valuemax={size} aria-valuenow={used} className="h-2 overflow-hidden rounded-look border border-control">
        <div className={`h-full ${isTight ? "bg-warn" : "bg-accent"}`} style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

/** What the model read and wrote for one answer, how fast, and how full its context was. */
export function AnswerMetrics({ usage, latencyMs }: AnswerMetricsProps) {
  const { calls, read_tokens, written_tokens, tokens_per_second, context_used, context_size, context_cut } = usage;
  return (
    <section aria-label="Model use" className="space-y-3 rounded-look border border-line bg-surface p-3 text-sm">
      <dl className="grid grid-cols-[repeat(auto-fit,minmax(7rem,1fr))] gap-3">
        <Figure label="Read" unit="tokens" note={calls > 1 ? `in ${calls} model calls` : undefined}>{count(read_tokens)}</Figure>
        <Figure label="Written" unit="tokens">{count(written_tokens)}</Figure>
        {tokens_per_second !== null && <Figure label="Writing speed" unit="tokens/s">{count(Math.round(tokens_per_second))}</Figure>}
        {latencyMs !== null && <Figure label="Time" unit="s">{(latencyMs / 1000).toFixed(1)}</Figure>}
      </dl>
      {context_size !== null && <ContextBar used={context_used} size={context_size} isCut={context_cut} />}
      {context_cut && (
        <p role="alert" className="rounded-look border-l-4 border-warn bg-warn-bg px-3 py-2 text-warn-text">
          <strong>The text did not fit.</strong> The model lost the start of it, which may include sources and rules. Do not rely on this text. In a long chat, start a new one.
        </p>
      )}
    </section>
  );
}
