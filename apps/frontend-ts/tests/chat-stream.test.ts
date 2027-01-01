import { describe, expect, it } from "vitest";
import type { ChatEvent } from "../lib/api-types";
import { type ChatStreamOptions, streamChat } from "../lib/chat-stream";

const DONE = { refusal: null, validation: { passed: true, warnings: [] }, latency_ms: 12, usage: null, model: null };
const SOURCE = { index: 1, filename: "case.pdf", page: 3, score: 0.57, snippet: "s", ocr_backend: null, region: null };
const encode = (text: string) => new TextEncoder().encode(text);

/** Same text as `format_event` in apps/backend-py/api/events.py, except that `é` stays unescaped. */
const wire = (name: string, data: unknown) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;

/** A reply that records whether it was cancelled. It stays open unless `end` says otherwise. */
function reply(chunks: Uint8Array[], end: "open" | "close" | "break" = "open") {
  const state = { cancelled: false };
  const queue = [...chunks];
  const body = new ReadableStream<Uint8Array>({
    pull(controller) {
      const chunk = queue.shift();
      if (chunk) controller.enqueue(chunk);
      else if (end === "close") controller.close();
      else if (end === "break") controller.error(new Error("broken"));
    },
    cancel() {
      state.cancelled = true;
    },
  });
  return { state, fetch: async () => new Response(body) };
}

async function collect(options: ChatStreamOptions): Promise<ChatEvent[]> {
  const events: ChatEvent[] = [];
  for await (const event of streamChat({ question: "What happened?" }, options)) events.push(event);
  return events;
}

describe("streamChat", () => {
  it("reads the same events however the bytes are split", async () => {
    const text = "Décision\n\nevent: done\n\ndata: {}";
    const bytes = encode(
      wire("sources", { sources: [SOURCE] }) + wire("token", { text }) + wire("done", DONE),
    );
    const middle = bytes.indexOf(0xc3) + 1; // é is the two bytes C3 A9
    expect(bytes[middle]).toBe(0xa9);

    const whole = await collect(reply([bytes]));
    const single = await collect(reply(Array.from(bytes, (byte) => Uint8Array.of(byte))));
    const split = await collect(reply([bytes.slice(0, middle), bytes.slice(middle)]));

    expect(whole).toEqual([
      { type: "sources", sources: [SOURCE], model: null },
      { type: "token", text },
      { type: "done", ...DONE },
    ]);
    expect(single).toEqual(whole);
    expect(split).toEqual(whole);
  });

  it("posts the question as JSON", async () => {
    const calls: unknown[] = [];
    await collect({
      fetch: async (url, init) => {
        calls.push([url, init?.method, init?.body]);
        return new Response(wire("done", DONE));
      },
    });
    expect(calls).toEqual([["/api/chat", "POST", '{"question":"What happened?"}']]);
  });

  it("calls fetch without a receiver, as browsers require", async () => {
    let receiver: unknown = "not called";
    await collect({
      fetch: async function (this: unknown) {
        receiver = this;
        return new Response(wire("done", DONE));
      },
    });
    expect(receiver).toBeUndefined();
  });

  it("passes on an error event and stops", async () => {
    const error = { code: "llm_unavailable", message: "No model." };
    const { state, fetch } = reply([encode(wire("error", error) + wire("token", { text: "late" }))]);
    expect(await collect({ fetch })).toEqual([{ type: "error", ...error }]);
    expect(state.cancelled).toBe(true);
  });

  it("uses the code and message of a refused request", async () => {
    const error = { code: "busy", message: "Another answer is being generated." };
    const fetch = async () => Response.json({ error }, { status: 409 });
    expect(await collect({ fetch })).toEqual([{ type: "error", ...error }]);
  });

  it.each(["not json", "{}", '{"error":{"code":1}}'])("reports the bad error body %s as internal", async (body) => {
    const events = await collect({ fetch: async () => new Response(body, { status: 500 }) });
    expect(events).toEqual([expect.objectContaining({ type: "error", code: "internal" })]);
  });

  it("reports a failed fetch as unreachable", async () => {
    const events = await collect({ fetch: () => Promise.reject(new TypeError("offline")) });
    expect(events).toEqual([expect.objectContaining({ type: "error", code: "unreachable" })]);
  });

  it("reports a broken connection as unreachable, after the text it did get", async () => {
    const events = await collect(reply([encode(wire("token", { text: "a" }))], "break"));
    expect(events).toEqual([
      { type: "token", text: "a" },
      expect.objectContaining({ type: "error", code: "unreachable" }),
    ]);
  });

  it("reports a stream without an ending as interrupted", async () => {
    const events = await collect(reply([encode(wire("token", { text: "a" }))], "close"));
    expect(events).toEqual([
      { type: "token", text: "a" },
      expect.objectContaining({ type: "error", code: "interrupted" }),
    ]);
  });

  it("ends silently and cancels when aborted while waiting", async () => {
    const { state, fetch } = reply([]);
    const controller = new AbortController();
    const pending = collect({ fetch, signal: controller.signal });
    setTimeout(() => controller.abort(), 5);
    expect(await pending).toEqual([]);
    expect(state.cancelled).toBe(true);
  });

  it("drops events that were already received when aborted", async () => {
    const { state, fetch } = reply([encode(wire("token", { text: "a" }) + wire("token", { text: "b" }))]);
    const controller = new AbortController();
    const events: ChatEvent[] = [];
    for await (const event of streamChat({ question: "q" }, { fetch, signal: controller.signal })) {
      events.push(event);
      controller.abort();
    }
    expect(events).toEqual([{ type: "token", text: "a" }]);
    expect(state.cancelled).toBe(true);
  });

  it("cancels when the caller stops reading early", async () => {
    const { state, fetch } = reply([encode(wire("token", { text: "a" }))]);
    for await (const event of streamChat({ question: "q" }, { fetch })) {
      expect(event.type).toBe("token");
      break;
    }
    expect(state.cancelled).toBe(true);
  });

  it.each([
    ["invalid JSON", "event: token\ndata: nope\n\n"],
    ["a missing field", wire("token", {})],
    ["a wrong source field", wire("sources", { sources: [{ ...SOURCE, index: "1" }] })],
    ["an incomplete ending", wire("done", { refusal: null })],
    ["an unknown event", wire("surprise", {})],
  ])("reports %s as internal and cancels", async (_name, text) => {
    const { state, fetch } = reply([encode(text)]);
    expect(await collect({ fetch })).toEqual([
      expect.objectContaining({ type: "error", code: "internal" }),
    ]);
    expect(state.cancelled).toBe(true);
  });
});
