import { isRecord } from "./api";
import { type ApiError, type ApiResult, collectionHeader, FAILED_CONNECTION, isCount, request } from "./request";

/** One document in the current collection. */
export interface StoredDocument {
  document_id: string;
  filename: string;
  file_type: string;
  chunk_count: number;
  /** What kind of document it is, such as `judgment`. */
  document_type: string;
  /** Who chose the type, or null if nobody did. */
  document_type_by: "model" | "user" | null;
}

/** Text taken from a file, without storing it. `pages` and `quality` are null except for PDFs. */
export interface DocumentPreview {
  text: string;
  characters: number;
  pages: number | null;
  quality: { status: "ok" | "warning" | "critical"; message: string } | null;
}

const FAILED_UPLOAD = "The file could not be sent. Check that it still exists and that the server is running.";
const BAD_NAME: ApiError = { code: "invalid_name", message: "The file name cannot be sent. Rename the file." };

function readDocuments(body: unknown): StoredDocument[] | null {
  if (!Array.isArray(body)) return null;
  const documents: StoredDocument[] = [];
  for (const item of body as unknown[]) {
    if (!isRecord(item)) return null;
    const { document_id, filename, file_type, chunk_count } = item;
    if (typeof document_id !== "string" || typeof filename !== "string") return null;
    if (typeof file_type !== "string" || !isCount(chunk_count)) return null;
    const document_type = typeof item.document_type === "string" ? item.document_type : "unknown";
    const by = item.document_type_by;
    documents.push({ document_id, filename, file_type, chunk_count, document_type, document_type_by: by === "model" || by === "user" ? by : null });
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
async function upload<T>(url: string, file: File, read: (body: unknown) => T | null, extra: Record<string, string> = {}): Promise<ApiResult<T>> {
  let name: string;
  try {
    name = encodeURIComponent(file.name);
  } catch {
    return { ok: false, error: BAD_NAME }; // Half of a character pair
  }
  const headers = { "Content-Type": "application/octet-stream", "X-Filename": name, ...extra };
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
 * @param collection - Collection the page shows. The server refuses the file if another one is open.
 * @returns The number of chunks.
 */
export function addDocument(file: File, collection: string | null): Promise<ApiResult<number>> {
  return upload("/api/documents", file, (body) => (isRecord(body) && isCount(body.chunks_created) ? body.chunks_created : null), collectionHeader(collection));
}

/** Name of a type as shown to the user: `patient_record` becomes "Patient record". */
export function typeLabel(type: string): string {
  return (type.charAt(0).toUpperCase() + type.slice(1)).replaceAll("_", " ");
}

/** Store the type the user chose for a document in the collection the page shows. */
export function setDocumentType(documentId: string, type: string, collection: string | null): Promise<ApiResult<true>> {
  const init = { method: "PUT", headers: { "Content-Type": "application/json", ...collectionHeader(collection) }, body: JSON.stringify({ type }) };
  return request(`/api/documents/${encodeURIComponent(documentId)}/type`, init, () => true as const, FAILED_CONNECTION);
}

/** Delete a document from the collection the page shows. One that is already gone counts as deleted. */
export async function deleteDocument(documentId: string, collection: string | null): Promise<ApiResult<true>> {
  const url = `/api/documents/${encodeURIComponent(documentId)}`;
  const result = await request(url, { method: "DELETE", headers: collectionHeader(collection) }, () => true as const, FAILED_CONNECTION);
  return !result.ok && result.error.code === "not_found" ? { ok: true, value: true } : result;
}
