import type { ApiStatus } from "../lib/api";

/** Properties of {@link StatusLine}. */
export interface StatusLineProps {
  /** Null when the server is unreachable, undefined before its first reply. */
  status: ApiStatus | null | undefined;
}

function describe(status: ApiStatus | null | undefined): string {
  if (status === undefined) return "Checking the server…";
  if (status === null) return "Server unreachable";
  if (status.ready === false) return "Model is loading…";
  if (status.llm_reachable === false) return "The language model is not reachable. Is Ollama running?";
  if (status.chunks === 0) {
    const place = status.collection === null || status.collection === "default" ? "" : ` in collection ${status.collection}`;
    return `No documents yet${place}. Add one under Documents.`;
  }
  const chunks = status.chunks === null ? "" : ` · ${status.chunks} chunks`;
  const collection = status.collection === null || status.collection === "default" ? "" : ` · collection ${status.collection}`;
  return `${status.model ?? "Unknown model"}${chunks}${collection}`;
}

/** One line about the server. Unknown values are left out, not shown as zero. */
export function StatusLine({ status }: StatusLineProps) {
  return <p role="status" className="min-w-0 wrap-anywhere text-muted">{describe(status)}</p>;
}
