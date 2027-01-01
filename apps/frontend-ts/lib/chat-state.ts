import type { ChatHistoryItem, Progress, Refusal, Source, TokenUsage } from "./api-types";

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
  /** Document types the question was limited to, or null for all documents. */
  types: string[] | null;
  progress: Progress | null;
  answer: string;
  sources: Source[];
  state: "streaming" | "done" | "stopped" | "failed";
  refusal: Refusal;
  validation: null | { passed: boolean; warnings: string[] };
  /** Time the server needed, once the answer is complete. */
  latencyMs: number | null;
  /** What the model read and wrote, once the answer is complete. */
  usage: TokenUsage | null;
  /** Model that writes the text, known once the search is done. Null for a refusal. */
  model: string | null;
  error: null | { code: string; message: string };
}

/** Changes to one conversation. */
export type ChatAction =
  | { type: "start"; id: number; question: string; summaryOf: SummaryTarget | null; types?: string[] | null }
  | ({ type: "progress"; id: number } & Progress)
  | { type: "sources"; id: number; sources: Source[]; model: string | null }
  | { type: "token"; id: number; text: string }
  | { type: "done"; id: number; refusal: Refusal; validation: { passed: boolean; warnings: string[] }; latency_ms: number; usage: TokenUsage | null; model: string | null }
  | { type: "error"; id: number; error: { code: string; message: string } }
  | { type: "stop"; id: number }
  | { type: "clear" };

/** Apply one change. Events for an exchange that is no longer streaming are ignored. */
export function chatReducer(exchanges: Exchange[], action: ChatAction): Exchange[] {
  if (action.type === "clear") return [];
  if (action.type === "start") {
    return [...exchanges, { id: action.id, question: action.question, summaryOf: action.summaryOf, types: action.types ?? null, progress: null, answer: "", sources: [], state: "streaming", refusal: null, validation: null, latencyMs: null, usage: null, model: null, error: null }];
  }
  return exchanges.map((exchange) => {
    if (exchange.id !== action.id) return exchange;
    switch (action.type) {
      case "sources": return exchange.state === "streaming" ? { ...exchange, sources: action.sources, model: action.model } : exchange;
      case "progress": return exchange.state === "streaming" ? { ...exchange, progress: { stage: action.stage, step: action.step, steps: action.steps } } : exchange;
      case "token": return exchange.state === "streaming" ? { ...exchange, answer: exchange.answer + action.text } : exchange;
      case "done": return exchange.state === "streaming" ? { ...exchange, state: "done", refusal: action.refusal, validation: action.validation, latencyMs: action.latency_ms, usage: action.usage, model: action.model } : exchange;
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
 * @param types - Types the next question is limited to. Earlier answers from other documents are then left out.
 * @returns The newest question and answer pairs that fit, oldest first.
 */
export function buildHistory(exchanges: Exchange[], limits: ExchangeLimits, types: string[] | null = null): ChatHistoryItem[] {
  const maxPairs = Math.floor(limits.history_items / 2);
  if (maxPairs < 1) return [];
  return exchanges
    .filter((exchange) => exchange.state === "done" && exchange.answer.trim() !== "")
    .filter((exchange) => types === null || (exchange.types?.every((type) => types.includes(type)) ?? false))
    .slice(-maxPairs)
    .flatMap(({ question, answer }): ChatHistoryItem[] => [
      { role: "user", content: cut(question, limits.history_item_chars) },
      { role: "assistant", content: cut(answer, limits.history_item_chars) },
    ]);
}
