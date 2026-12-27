import type { Job } from "./use-job";

/** Why no question can be sent during a job. */
export const WAIT_REASONS: Record<Job, string> = {
  add: "Adding documents. You can send your question when this is done.",
  preview: "Reading a document. You can send your question when this is done.",
  delete: "Deleting. You can send your question when this is done.",
  collection: "Changing the collection. You can send your question when this is done.",
  type: "Changing the type of a document. You can send your question when this is done.",
  model: "Changing the model. You can send your question when this is done.",
};

/** Shown in a chat during a comparison. */
export const COMPARING = "Comparing two answers. You can send your question when this is done.";
/** Shown in the compare view during an answer. */
export const CHATTING = "The chat is writing an answer. You can send your question when this is done.";
/** Shown in a chat during an answer of another one. */
export const OTHER_CHAT = "Another chat is writing an answer. You can send your question when this is done.";
