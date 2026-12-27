/** Subject area that picks the prompt. */
export type ChatDomain = "default" | "legal" | "medical";

/** One earlier message of the conversation. */
export interface ChatHistoryItem {
  role: "user" | "assistant";
  content: string;
}

/** Answer settings. The server fills in what is left out. */
export interface ChatSettings {
  domain?: ChatDomain;
  temperature?: number;
  max_tokens?: number;
  n_results?: number;
  min_confidence?: number;
  /** Whether to refuse an order to ignore the documents. */
  refuse_injection?: boolean;
  /** Search only documents of these types. Left out: all documents. */
  document_types?: string[];
}

/** Body of `POST /api/chat`. */
export interface ChatRequest {
  question: string;
  history?: ChatHistoryItem[];
  settings?: ChatSettings;
}

/** One of the two setups that were evaluated. */
export type CompareSetup = "basic" | "full";

/** Body of `POST /api/compare`. */
export interface CompareRequest {
  question: string;
  setup: CompareSetup;
  domain: ChatDomain;
  refuse_injection?: boolean;
}

/** A document chunk behind the answer. `index` matches the `[1]` in its text. */
export interface Source {
  index: number;
  filename: string;
  page: number | null;
  score: number;
  snippet: string;
  ocr_backend: string | null;
  region: "footnote" | null;
}

/** Position in the work before the text of a summary starts. */
export interface Progress {
  stage: "read" | "combine";
  step: number;
  steps: number;
}

/** Why a question got no answer from the model, or null if it did. */
export type Refusal = null | "low_confidence" | "blocked_question";

/** One step of an answer. `type` is the name of the server-sent event. */
export type ChatEvent =
  | ({ type: "progress" } & Progress)
  | { type: "sources"; sources: Source[] }
  | { type: "token"; text: string }
  | {
      type: "done";
      refusal: Refusal;
      validation: { passed: boolean; warnings: string[] };
      latency_ms: number;
    }
  | { type: "error"; code: string; message: string };
