import { readFileSync } from "node:fs";
import { vi } from "vitest";
import type { ChatRequest } from "../lib/api-types";

/** Reply saved from the real API. tests/test_web_fixtures.py keeps it up to date. */
export const fixture = (name: string) => readFileSync(`tests/fixtures/${name}`, "utf-8");

/** One event in the format of `format_event` in apps/backend-py/api/events.py. */
export const wire = (name: string, data: unknown) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
export const token = (text: string) => wire("token", { text });
export const done = (validation = { passed: true, warnings: [] as string[] }, model: string | null = null) =>
  wire("done", { refusal: null, validation, latency_ms: 1, model });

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

export const STATUS = { ready: true, busy: false, backend: "ollama", model: "qwen2.5:7b", llm_reachable: true, chunks: 4, collection: "default", compare: false, ram: { available_gb: 4, total_gb: 8 }, gpu: null };
export const SETTINGS = {
  temperature: { default: 0.2, min: 0, max: 1.5 },
  max_tokens: { default: 512, min: 64, max: 2048 },
  n_results: { default: 5, min: 1, max: 5 },
  min_confidence: { default: 0.3, min: 0, max: 1 },
  domain: { default: "default", options: ["default", "legal", "medical"] },
  limits: { question_chars: 1000, history_items: 20, history_item_chars: 20000, upload_mb: 50, upload_types: [".pdf", ".txt", ".md", ".docx"] },
};
export const STORED = { document_id: "id-1", filename: "case.pdf", file_type: "pdf", chunk_count: 4, document_type: "unknown", document_type_by: null };

/** Replies saved from the real API: `list`, and each run under its name. */
export const EVALS = JSON.parse(fixture("evals.json"));
export const savedEvals = (url: string) => Response.json(EVALS[url.split("/")[3] ?? "list"]);

/** Collections and models kept in memory, like the server does. */
function library() {
  const state = { current: "default", collections: ["default", "work"], model: "qwen2.5:7b" };
  const models = [{ name: "llama3.2:3b", size_gb: 1.88, tested: false }, { name: "qwen2.5:7b", size_gb: 4.36, tested: true }];
  const list = () => Response.json({ current: state.current, collections: state.collections });
  return (method: string, url: string, body: BodyInit | null | undefined): Response => {
    const name = body ? String(JSON.parse(String(body)).name) : decodeURIComponent(url.split("/")[3] ?? "");
    if (url.startsWith("/api/models")) {
      if (method === "PUT") state.model = name;
      return Response.json({ current: state.model, ...(method === "GET" ? { models } : {}) });
    }
    if (method === "POST") state.collections = [...state.collections, name];
    if (method === "PUT") state.current = name;
    if (method === "DELETE") {
      state.collections = state.collections.filter((item) => item !== name);
      return new Response(null, { status: 204 });
    }
    return list();
  };
}

type Reply = string | Response | Promise<Response>;

/** Answers a documents request. The default server has one stored document. */
export type Documents = (method: string, url: string, init?: RequestInit) => Response | Promise<Response>;

/** Replace `fetch`. Each chat request takes the next reply. `status: null` means unreachable. */
export function fakeServer(replies: Reply[], options: { status?: object | null; settings?: Promise<Response>; documents?: Documents; evals?: (path: string) => Response; library?: (method: string, url: string, body?: BodyInit | null) => Response | Promise<Response> } = {}) {
  const requests: { url: string; body: ChatRequest; headers: HeadersInit | undefined; signal: AbortSignal | null | undefined }[] = [];
  const state = { status: options.status === undefined ? STATUS : options.status, statusReads: 0 };
  const answerLibrary = options.library ?? library();
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit): Promise<Response> => {
    if (url === "/api/settings") return options.settings ?? Response.json(SETTINGS);
    if (url === "/api/status") {
      state.statusReads += 1;
      if (state.status === null) throw new TypeError("offline");
      return Response.json(state.status);
    }
    if (url.startsWith("/api/evals")) return (options.evals ?? savedEvals)(url);
    if (url.startsWith("/api/collections") || url.startsWith("/api/models")) return answerLibrary(init?.method ?? "GET", url, init?.body);
    if (url.startsWith("/api/documents") && !url.endsWith("/summary")) return (options.documents ?? (() => Response.json([STORED])))(init?.method ?? "GET", url, init);
    requests.push({ url, body: init?.body ? JSON.parse(String(init.body)) : {}, headers: init?.headers, signal: init?.signal });
    const reply = replies.shift();
    if (reply === undefined) throw new TypeError("offline");
    return typeof reply === "string" ? new Response(reply) : reply;
  });
  return { requests, state };
}
