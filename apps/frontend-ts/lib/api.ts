import type { ChatDomain } from "./api-types";
import type { UploadLimits } from "./chosen-files";

/** The parts of `GET /api/status` that the page shows. Unknown values are null. */
export interface ApiStatus {
  ready: boolean | null;
  busy: boolean | null;
  backend: string | null;
  model: string | null;
  llm_reachable: boolean | null;
  chunks: number | null;
  collection: string | null;
  /** Whether the open collection can be used to compare the two setups. */
  compare: boolean;
  ram: { available_gb: number; total_gb: number } | null;
  gpu: { free_mb: number; total_mb: number } | null;
}

/** Number settings of an answer. */
export const RANGE_NAMES = ["temperature", "max_tokens", "n_results", "min_confidence"] as const;
export type RangeName = (typeof RANGE_NAMES)[number];

/** Default, lowest and highest value. */
export interface Range {
  default: number;
  min: number;
  max: number;
}

/** The parts of `GET /api/settings` that the page uses. */
export interface ApiSettings {
  domain: { default: ChatDomain; options: ChatDomain[] };
  ranges: Record<RangeName, Range>;
  /** Whether suspicious questions are refused at the start. Null: this cannot be switched. */
  refuse_injection: boolean | null;
  /** Types a stored document can have. Empty: there is no menu. */
  document_types: string[];
  limits: { question_chars: number; history_items: number; history_item_chars: number } & UploadLimits;
}

/** Used when the server does not send its settings. Same values as docs/web_api.md. */
export const FALLBACK_SETTINGS: ApiSettings = {
  domain: { default: "default", options: ["default", "legal", "medical"] },
  ranges: {
    temperature: { default: 0.2, min: 0, max: 1.5 },
    max_tokens: { default: 512, min: 64, max: 2048 },
    n_results: { default: 5, min: 1, max: 5 },
    min_confidence: { default: 0.3, min: 0, max: 1 },
  },
  refuse_injection: null,
  document_types: [],
  limits: { question_chars: 1000, history_items: 20, history_item_chars: 20_000, upload_mb: 50, upload_types: [".pdf", ".txt", ".md", ".docx"] },
};

/** Whether a value is an object with named fields. */
export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function nullableString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function nullableBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function nullableNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function readMemory(value: unknown): Pick<ApiStatus, "ram" | "gpu"> {
  if (!isRecord(value)) return { ram: null, gpu: null };
  const ram = isRecord(value.ram) ? value.ram : {};
  const gpu = isRecord(value.gpu) ? value.gpu : {};
  const [available_gb, total_gb] = [nullableNumber(ram.available_gb), nullableNumber(ram.total_gb)];
  const [free_mb, total_mb] = [nullableNumber(gpu.free_mb), nullableNumber(gpu.total_mb)];
  return {
    ram: available_gb !== null && total_gb !== null ? { available_gb, total_gb } : null,
    gpu: free_mb !== null && total_mb !== null ? { free_mb, total_mb } : null,
  };
}

function readRanges(value: Record<string, unknown>): ApiSettings["ranges"] | null {
  const read = (name: RangeName): Range | null => {
    const range = value[name];
    if (!isRecord(range)) return null;
    const { default: start, min, max } = range;
    return typeof start === "number" && typeof min === "number" && typeof max === "number" ? { default: start, min, max } : null;
  };
  const [temperature, max_tokens, n_results, min_confidence] = [read("temperature"), read("max_tokens"), read("n_results"), read("min_confidence")];
  return temperature && max_tokens && n_results && min_confidence ? { temperature, max_tokens, n_results, min_confidence } : null;
}

function readTypes(value: unknown): string[] {
  const options = isRecord(value) ? value.options : null;
  return Array.isArray(options) ? options.filter((type): type is string => typeof type === "string") : [];
}

/** Read server status. A failed or unusable reply returns null. */
export async function getStatus(signal?: AbortSignal): Promise<ApiStatus | null> {
  try {
    const response = await fetch("/api/status", { signal });
    if (!response.ok) return null;
    const value: unknown = await response.json();
    if (!isRecord(value)) return null;
    return {
      ready: nullableBoolean(value.ready), busy: nullableBoolean(value.busy),
      backend: nullableString(value.backend), model: nullableString(value.model),
      llm_reachable: nullableBoolean(value.llm_reachable), chunks: nullableNumber(value.chunks),
      collection: nullableString(value.collection), compare: value.compare === true, ...readMemory(value),
    };
  } catch {
    return null;
  }
}

/** Read domain choices and limits. A failed or unusable reply returns null. */
export async function getSettings(signal?: AbortSignal): Promise<ApiSettings | null> {
  try {
    const response = await fetch("/api/settings", { signal });
    if (!response.ok) return null;
    const value: unknown = await response.json();
    if (!isRecord(value) || !isRecord(value.domain) || !isRecord(value.limits)) return null;
    if (!Array.isArray(value.domain.options)) return null;
    const ranges = readRanges(value);
    if (!ranges) return null;
    const defaultDomain = value.domain.default;
    if (defaultDomain !== "default" && defaultDomain !== "legal" && defaultDomain !== "medical") return null;
    const options: ChatDomain[] = [];
    for (const option of value.domain.options) {
      if (option === "default" || option === "legal" || option === "medical") options.push(option);
      else return null;
    }
    const { question_chars, history_items, history_item_chars, upload_mb, upload_types } = value.limits;
    if (typeof question_chars !== "number" || typeof history_items !== "number" || typeof history_item_chars !== "number") return null;
    if (typeof upload_mb !== "number" || !Array.isArray(upload_types)) return null;
    if (![question_chars, history_items, history_item_chars, upload_mb].every((item) => Number.isFinite(item))) return null;
    if (!upload_types.every((type): type is string => typeof type === "string")) return null;
    return {
      domain: { default: defaultDomain, options },
      ranges,
      refuse_injection: nullableBoolean(value.refuse_injection),
      document_types: readTypes(value.document_types),
      limits: {
        question_chars,
        history_items,
        history_item_chars,
        upload_mb,
        upload_types,
      },
    };
  } catch {
    return null;
  }
}
