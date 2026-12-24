import { isRecord } from "./api";

/** Why a request failed. `message` can be shown as it is. */
export interface ApiError {
  code: string;
  message: string;
}

/** A checked reply, or the reason why there is none. */
export type ApiResult<T> = { ok: true; value: T } | { ok: false; error: ApiError };

/** Text for a request that got no reply. */
export const FAILED_CONNECTION = "The connection to the server failed.";
const BUSY = "The app is busy. Try again in a moment.";

function failure(code: string, message: string): { ok: false; error: ApiError } {
  return { ok: false, error: { code, message } };
}

async function readError(response: Response): Promise<{ ok: false; error: ApiError }> {
  const body: unknown = await response.json().catch(() => null);
  const error = isRecord(body) && isRecord(body.error) ? body.error : {};
  if (error.code === "busy") return failure("busy", BUSY);
  if (typeof error.code === "string" && typeof error.message === "string") return failure(error.code, error.message);
  return failure("unknown", `The server failed with status ${response.status}.`);
}

/** The collection the page shows, once the server has named it. Read it at the moment of a request. */
export type ShownCollection = { readonly current: string | null };

/** Header that makes the server refuse work meant for another collection than the open one. */
export function collectionHeader(collection: string | null): Record<string, string> {
  return collection === null ? {} : { "X-Collection": collection };
}

/** Send a request and check its reply. `read` returns null for a reply that cannot be used. */
export async function request<T>(url: string, init: RequestInit, read: (body: unknown) => T | null, offline: string): Promise<ApiResult<T>> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    return failure("network", offline);
  }
  if (!response.ok) return readError(response);
  const body: unknown = response.status === 204 ? null : await response.json().catch(() => undefined);
  const value = read(body);
  return value === null ? failure("unusable_reply", "The server sent a reply that cannot be read.") : { ok: true, value };
}

/** Whether a value is a whole number from 0 up. */
export function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}
