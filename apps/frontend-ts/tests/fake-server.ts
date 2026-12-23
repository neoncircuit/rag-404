import { readFileSync } from "node:fs";
import { vi } from "vitest";
import type { ChatRequest } from "../lib/api-types";

/** Reply saved from the real API. tests/test_web_fixtures.py keeps it up to date. */
export const fixture = (name: string) => readFileSync(`tests/fixtures/${name}`, "utf-8");

/** One event in the format of `format_event` in apps/backend-py/api/events.py. */
export const wire = (name: string, data: unknown) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
export const token = (text: string) => wire("token", { text });
export const done = (validation = { passed: true, warnings: [] as string[] }) =>
  wire("done", { refusal: null, validation, latency_ms: 1 });

/** A chat reply that the test writes piece by piece. */
export function openReply() {
  let controller: ReadableStreamDefaultController<Uint8Array> | undefined;
  const body = new ReadableStream<Uint8Array>({ start: (value) => void (controller = value) });
  return {
    response: new Response(body),
    send: (text: string) => controller?.enqueue(new TextEncoder().encode(text)),
    end: () => controller?.close(),
  };
}

export const STATUS = { ready: true, busy: false, backend: "ollama", model: "qwen2.5:7b", llm_reachable: true, chunks: 4 };
const SETTINGS = {
  domain: { default: "default", options: ["default", "legal", "medical"] },
  limits: { question_chars: 1000, history_items: 20, history_item_chars: 20000, upload_mb: 50, upload_types: [".pdf", ".txt", ".md", ".docx"] },
};
export const STORED = { document_id: "id-1", filename: "case.pdf", file_type: "pdf", chunk_count: 4 };

/** Replies saved from the real API: `list`, and each run under its name. */
export const EVALS = JSON.parse(fixture("evals.json"));
export const savedEvals = (url: string) => Response.json(EVALS[url.split("/")[3] ?? "list"]);

type Reply = string | Response | Promise<Response>;

/** Answers a documents request. The default server has one stored document. */
export type Documents = (method: string, url: string, init?: RequestInit) => Response | Promise<Response>;

/** Replace `fetch`. Each chat request takes the next reply. `status: null` means unreachable. */
export function fakeServer(replies: Reply[], options: { status?: object | null; settings?: Promise<Response>; documents?: Documents; evals?: (path: string) => Response } = {}) {
  const requests: { body: ChatRequest; signal: AbortSignal | null | undefined }[] = [];
  const state = { status: options.status === undefined ? STATUS : options.status, statusReads: 0 };
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit): Promise<Response> => {
    if (url === "/api/settings") return options.settings ?? Response.json(SETTINGS);
    if (url === "/api/status") {
      state.statusReads += 1;
      if (state.status === null) throw new TypeError("offline");
      return Response.json(state.status);
    }
    if (url.startsWith("/api/evals")) return (options.evals ?? savedEvals)(url);
    if (url.startsWith("/api/documents")) return (options.documents ?? (() => Response.json([STORED])))(init?.method ?? "GET", url, init);
    requests.push({ body: JSON.parse(String(init?.body)), signal: init?.signal });
    const reply = replies.shift();
    if (reply === undefined) throw new TypeError("offline");
    return typeof reply === "string" ? new Response(reply) : reply;
  });
  return { requests, state };
}
