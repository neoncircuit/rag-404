import type { ChatEvent, ChatRequest, CompareRequest } from "./api-types";
import { parseErrorBody, parseEvent } from "./chat-events";
import { collectionHeader } from "./request";

const EVENT_END = "\n\n";

const INTERNAL: ChatEvent = {
  type: "error",
  code: "internal",
  message: "The server sent a reply that could not be read.",
};
const UNREACHABLE: ChatEvent = {
  type: "error",
  code: "unreachable",
  message: "The connection to the server failed.",
};
const INTERRUPTED: ChatEvent = {
  type: "error",
  code: "interrupted",
  message: "The answer stopped before it was complete.",
};

/** Options of {@link streamChat}. */
export interface ChatStreamOptions {
  /** Stops the answer. The generator then ends without an event. */
  signal?: AbortSignal;
  /** Collection the page shows. The server refuses the request if another one is open. */
  collection?: string | null;
  /** Replaces the browser's `fetch`, for tests. */
  fetch?: typeof globalThis.fetch;
}

async function* readEvents(
  body: ReadableStream<Uint8Array>,
  signal?: AbortSignal,
): AsyncGenerator<ChatEvent, void, undefined> {
  const reader = body.getReader();
  // Cancelling a broken stream rejects, and there is nothing left to stop then.
  const cancel = () => void reader.cancel().catch(() => undefined);
  signal?.addEventListener("abort", cancel, { once: true });

  try {
    const decoder = new TextDecoder();
    let buffer = "";
    while (!signal?.aborted) {
      const { done, value } = await reader.read();
      if (done) {
        if (!signal?.aborted) yield INTERRUPTED;
        return;
      }
      buffer += decoder.decode(value, { stream: true });

      const blocks = buffer.split(EVENT_END);
      buffer = blocks.pop() ?? "";
      for (const block of blocks) {
        const event = parseEvent(block) ?? INTERNAL;
        yield event;
        if (signal?.aborted || event.type === "done" || event.type === "error") return;
      }
    }
  } finally {
    // Also runs when the caller leaves its loop early, so the server stops generating.
    signal?.removeEventListener("abort", cancel);
    cancel();
  }
}

async function* streamEvents(
  url: string,
  { headers, ...init }: { headers?: Record<string, string>; body?: string },
  { signal, collection = null, fetch = globalThis.fetch }: ChatStreamOptions,
): AsyncGenerator<ChatEvent, void, undefined> {
  try {
    const response = await fetch(url, { ...init, headers: { ...headers, ...collectionHeader(collection) }, method: "POST", signal });
    if (response.status !== 200) {
      const error = parseErrorBody(await response.text()) ?? INTERNAL;
      if (!signal?.aborted) yield error;
    } else if (response.body === null) {
      yield INTERNAL;
    } else {
      yield* readEvents(response.body, signal);
    }
  } catch {
    if (!signal?.aborted) yield UNREACHABLE;
  }
}

function jsonBody(request: ChatRequest | CompareRequest) {
  return { headers: { "Content-Type": "application/json" }, body: JSON.stringify(request) };
}

/**
 * Ask a question and read the answer as it is written.
 *
 * Never throws for a failed request: every failure is one last `error` event.
 *
 * @param request - Question, earlier messages and settings.
 * @param options - Abort signal, and a replacement for `fetch`.
 * @returns The events in order. The last one is `done` or `error`, unless the caller aborts.
 */
export function streamChat(request: ChatRequest, options: ChatStreamOptions = {}): AsyncGenerator<ChatEvent, void, undefined> {
  return streamEvents("/api/chat", jsonBody(request), options);
}

/** Ask one of the evaluated setups. The events are those of {@link streamChat}. */
export function streamCompare(request: CompareRequest, options: ChatStreamOptions = {}): AsyncGenerator<ChatEvent, void, undefined> {
  return streamEvents("/api/compare", jsonBody(request), options);
}

/** Summarise a stored document. The events are those of {@link streamChat}, with `progress` before the text. */
export function streamSummary(documentId: string, options: ChatStreamOptions = {}): AsyncGenerator<ChatEvent, void, undefined> {
  return streamEvents(`/api/documents/${encodeURIComponent(documentId)}/summary`, {}, options);
}
