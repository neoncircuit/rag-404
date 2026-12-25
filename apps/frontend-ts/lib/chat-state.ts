import type { ChatHistoryItem, Progress, Refusal, Source } from "./api-types";

/** Server limits on the history of a request. */
export interface ExchangeLimits {
  history_items: number;
  history_item_chars: number;
}

/** A document to summarise. */
export interface SummaryTarget {
  document_id: string;
  filename: string;
}

/** One question, or a request for a summary, and what came back for it. */
export interface Exchange {
  id: number;
  question: string;
  /** Set for a summary, null for a question. */
  summaryOf: SummaryTarget | null;
  progress: Progress | null;
  answer: string;
  sources: Source[];
  state: "streaming" | "done" | "stopped" | "failed";
  refusal: Refusal;
  validation: null | { passed: boolean; warnings: string[] };
  /** Time the server needed, once the answer is complete. */
  latencyMs: number | null;
  error: null | { code: string; message: string };
}

/** Changes to the conversation. */
export type ChatAction =
  | { type: "start"; id: number; question: string; summaryOf: SummaryTarget | null }
  | ({ type: "progress"; id: number } & Progress)
  | { type: "sources"; id: number; sources: Source[] }
  | { type: "token"; id: number; text: string }
  | { type: "done"; id: number; refusal: Refusal; validation: { passed: boolean; warnings: string[] }; latency_ms: number }
  | { type: "error"; id: number; error: { code: string; message: string } }
  | { type: "stop"; id: number }
  | { type: "clear" };

/** Apply one change. Events for an exchange that is no longer streaming are ignored. */
export function chatReducer(exchanges: Exchange[], action: ChatAction): Exchange[] {
  if (action.type === "clear") return [];
  if (action.type === "start") {
    return [...exchanges, { id: action.id, question: action.question, summaryOf: action.summaryOf, progress: null, answer: "", sources: [], state: "streaming", refusal: null, validation: null, latencyMs: null, error: null }];
  }
  return exchanges.map((exchange) => {
    if (exchange.id !== action.id) return exchange;
    switch (action.type) {
      case "sources": return exchange.state === "streaming" ? { ...exchange, sources: action.sources } : exchange;
      case "progress": return exchange.state === "streaming" ? { ...exchange, progress: { stage: action.stage, step: action.step, steps: action.steps } } : exchange;
      case "token": return exchange.state === "streaming" ? { ...exchange, answer: exchange.answer + action.text } : exchange;
      case "done": return exchange.state === "streaming" ? { ...exchange, state: "done", refusal: action.refusal, validation: action.validation, latencyMs: action.latency_ms } : exchange;
      case "error": return exchange.state === "streaming" ? { ...exchange, state: "failed", error: action.error } : exchange;
      case "stop": return exchange.state === "streaming" ? { ...exchange, state: "stopped" } : exchange;
      default: return exchange;
    }
  });
}

function cut(text: string, limit: number): string {
  return Array.from(text).slice(0, limit).join("");
}

/**
 * Build the earlier messages of a request from answers that were completed.
 *
 * @param exchanges - The conversation so far.
 * @param limits - `history_items` counts messages, so a question with its answer uses two.
 * @returns The newest question and answer pairs that fit, oldest first.
 */
export function buildHistory(exchanges: Exchange[], limits: ExchangeLimits): ChatHistoryItem[] {
  const maxPairs = Math.floor(limits.history_items / 2);
  if (maxPairs < 1) return [];
  return exchanges
    .filter((exchange) => exchange.state === "done" && exchange.answer.trim() !== "")
    .slice(-maxPairs)
    .flatMap(({ question, answer }): ChatHistoryItem[] => [
      { role: "user", content: cut(question, limits.history_item_chars) },
      { role: "assistant", content: cut(answer, limits.history_item_chars) },
    ]);
}
