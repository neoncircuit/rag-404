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
  /** `overview` is not a part of the document: the model wrote it when the document was added. */
  region: "footnote" | "overview" | null;
}

/** How the page names a source with the region `overview`. */
export const OVERVIEW_LABEL = "overview written by the AI";

/** Position in the work before the text of a summary starts. */
export interface Progress {
  stage: "read" | "combine";
  step: number;
  steps: number;
}

/** Why a question got no answer from the model, or null if it did. */
export type Refusal = null | "low_confidence" | "blocked_question";

/** Tokens of all model calls of one answer. Null fields are unknown. */
export interface TokenUsage {
  calls: number;
  read_tokens: number;
  written_tokens: number;
  tokens_per_second: number | null;
  /** Prompt and reply of the fullest call. */
  context_used: number;
  /** Most tokens the model can hold. */
  context_size: number | null;
  /** Whether text was lost because it did not fit. */
  context_cut: boolean;
}

/** One step of an answer. `type` is the name of the server-sent event. */
export type ChatEvent =
  | ({ type: "progress" } & Progress)
  /** The model is the one that writes now. Null for a refusal. */
  | { type: "sources"; sources: Source[]; model: string | null }
  | { type: "token"; text: string }
  | {
      type: "done";
      refusal: Refusal;
      validation: { passed: boolean; warnings: string[] };
      latency_ms: number;
      /** Null if the model was not asked or gave no counts. */
      usage: TokenUsage | null;
      /** Model that wrote the text. Null for a refusal. */
      model: string | null;
    }
  | { type: "error"; code: string; message: string };
