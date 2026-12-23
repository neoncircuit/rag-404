import { isRecord } from "./api";

/** One document in the current collection. */
export interface StoredDocument {
  document_id: string;
  filename: string;
  file_type: string;
  chunk_count: number;
}

/** Text taken from a file, without storing it. `pages` and `quality` are null except for PDFs. */
export interface DocumentPreview {
  text: string;
  characters: number;
  pages: number | null;
  quality: { status: "ok" | "warning" | "critical"; message: string } | null;
}

/** Why a request failed. `message` can be shown as it is. */
export interface ApiError {
  code: string;
  message: string;
}

/** A checked reply, or the reason why there is none. */
export type ApiResult<T> = { ok: true; value: T } | { ok: false; error: ApiError };

const BUSY = "The app is busy. Try again in a moment.";
const FAILED_CONNECTION = "The connection to the server failed.";
const FAILED_UPLOAD = "The file could not be sent. Check that it still exists and that the server is running.";
const BAD_NAME: ApiError = { code: "invalid_name", message: "The file name cannot be sent. Rename the file." };

function failure(code: string, message: string): { ok: false; error: ApiError } {
  return { ok: false, error: { code, message } };
}

async function readError(response: Response): Promise<{ ok: false; error: ApiError }> {
  if (response.status === 409) return failure("busy", BUSY);
  const body: unknown = await response.json().catch(() => null);
  const error = isRecord(body) && isRecord(body.error) ? body.error : {};
  if (typeof error.code === "string" && typeof error.message === "string") return failure(error.code, error.message);
  return failure("unknown", `The server failed with status ${response.status}.`);
}

/** Send a request and check its reply. `read` returns null for a reply that cannot be used. */
async function request<T>(url: string, init: RequestInit, read: (body: unknown) => T | null, offline: string): Promise<ApiResult<T>> {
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

function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

function readDocuments(body: unknown): StoredDocument[] | null {
  if (!Array.isArray(body)) return null;
  const documents: StoredDocument[] = [];
  for (const item of body as unknown[]) {
    if (!isRecord(item)) return null;
    const { document_id, filename, file_type, chunk_count } = item;
    if (typeof document_id !== "string" || typeof filename !== "string") return null;
    if (typeof file_type !== "string" || !isCount(chunk_count)) return null;
    documents.push({ document_id, filename, file_type, chunk_count });
  }
  return documents;
}

function readQuality(value: unknown): DocumentPreview["quality"] | undefined {
  if (value === null) return null;
  if (!isRecord(value) || typeof value.message !== "string") return undefined;
  const { status, message } = value;
  return status === "ok" || status === "warning" || status === "critical" ? { status, message } : undefined;
}

function readPreview(body: unknown): DocumentPreview | null {
  if (!isRecord(body)) return null;
  const { text, characters, pages } = body;
  const quality = readQuality(body.quality);
  if (typeof text !== "string" || !isCount(characters) || quality === undefined) return null;
  if (pages !== null && !isCount(pages)) return null;
  return { text, characters, pages, quality };
}

/** The name goes in a header, not in the address, because addresses are written to the server log. */
async function upload<T>(url: string, file: File, read: (body: unknown) => T | null): Promise<ApiResult<T>> {
  let name: string;
  try {
    name = encodeURIComponent(file.name);
  } catch {
    return { ok: false, error: BAD_NAME }; // Half of a character pair
  }
  const headers = { "Content-Type": "application/octet-stream", "X-Filename": name };
  return request(url, { method: "POST", headers, body: file }, read, FAILED_UPLOAD);
}

/** Read the documents of the current collection. */
export function listDocuments(): Promise<ApiResult<StoredDocument[]>> {
  return request("/api/documents", {}, readDocuments, FAILED_CONNECTION);
}

/** Read the text of a file without storing it. */
export function previewDocument(file: File): Promise<ApiResult<DocumentPreview>> {
  return upload("/api/documents/preview", file, readPreview);
}

/**
 * Store one file. The server finishes this even when the page is left.
 *
 * @returns The number of chunks.
 */
export function addDocument(file: File): Promise<ApiResult<number>> {
  return upload("/api/documents", file, (body) => (isRecord(body) && isCount(body.chunks_created) ? body.chunks_created : null));
}

/** Delete a document. One that is already gone counts as deleted. */
export async function deleteDocument(documentId: string): Promise<ApiResult<true>> {
  const url = `/api/documents/${encodeURIComponent(documentId)}`;
  const result = await request(url, { method: "DELETE" }, () => true as const, FAILED_CONNECTION);
  return !result.ok && result.error.code === "not_found" ? { ok: true, value: true } : result;
}
