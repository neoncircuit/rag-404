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
}

/** The parts of `GET /api/settings` that the page uses. */
export interface ApiSettings {
  domain: { default: ChatDomain; options: ChatDomain[] };
  limits: { question_chars: number; history_items: number; history_item_chars: number } & UploadLimits;
}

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
