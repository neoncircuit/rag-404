import type { DocumentPreview } from "./documents-api";
import type { ApiError } from "./request";

/** What the server accepts. */
export interface UploadLimits {
  upload_mb: number;
  upload_types: string[];
}

/** Where a chosen file stands. A rejected one is never sent. */
export type FileState =
  | { name: "ready" | "waiting" | "adding" }
  | { name: "added"; chunks: number }
  | { name: "failed" | "rejected"; reason: string };

/** Text of a file, or why it could not be read. */
export type PreviewState = { name: "loading" } | { name: "shown"; preview: DocumentPreview } | { name: "failed"; error: ApiError };

/** One file on the list of files to add. It exists only in the memory of the page. */
export interface ChosenFile {
  id: number;
  file: File;
  state: FileState;
  preview: PreviewState | null;
}

const MB = 1024 * 1024;

/** Decide whether a file can be sent. The server may close the connection on a file that is too large. */
export function checkFile(file: File, limits: UploadLimits): FileState {
  const name = file.name.toLowerCase();
  if (!limits.upload_types.some((type) => name.endsWith(type))) {
    return { name: "rejected", reason: `Only ${formatTypes(limits.upload_types)} files can be added.` };
  }
  if (file.size > limits.upload_mb * MB) return { name: "rejected", reason: `The file is larger than ${limits.upload_mb} MB.` };
  return { name: "ready" };
}

/** Write the types as ".pdf, .txt or .md". */
export function formatTypes(types: string[]): string {
  return types.length < 2 ? types.join("") : `${types.slice(0, -1).join(", ")} or ${types.at(-1)}`;
}

/** Write a size in bytes, KB or MB. */
export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} bytes`;
  return bytes < MB ? `${Math.round(bytes / 1024)} KB` : `${(bytes / MB).toFixed(1)} MB`;
}

/** Write a number of chunks. */
export function formatChunks(count: number): string {
  return count === 1 ? "1 chunk" : `${count} chunks`;
}

/** Say where a file stands. */
export function describeState(state: FileState): string {
  switch (state.name) {
    case "ready": return "Ready";
    case "waiting": return "Waiting";
    case "adding": return "Adding…";
    case "added": return `Added · ${formatChunks(state.chunks)}`;
    default: return `Failed: ${state.reason}`;
  }
}
