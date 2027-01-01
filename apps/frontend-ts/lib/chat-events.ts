import type { ChatEvent, Source, TokenUsage } from "./api-types";

type ErrorEvent = Extract<ChatEvent, { type: "error" }>;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

function isSource(value: unknown): value is Source {
  return (
    isRecord(value) &&
    typeof value.index === "number" &&
    isString(value.filename) &&
    (value.page === null || typeof value.page === "number") &&
    typeof value.score === "number" &&
    isString(value.snippet) &&
    (value.ocr_backend === null || isString(value.ocr_backend)) &&
    (value.region === null || value.region === "footnote" || value.region === "overview")
  );
}

function toError(value: unknown): ErrorEvent | null {
  if (!isRecord(value) || !isString(value.code) || !isString(value.message)) return null;
  return { type: "error", code: value.code, message: value.message };
}

function isUsage(value: unknown): value is TokenUsage {
  return (
    isRecord(value) &&
    [value.calls, value.read_tokens, value.written_tokens, value.context_used].every((item) => typeof item === "number") &&
    [value.tokens_per_second, value.context_size].every((item) => item === null || typeof item === "number") &&
    typeof value.context_cut === "boolean"
  );
}

function toDone(data: Record<string, unknown>): ChatEvent | null {
  const { refusal, validation, latency_ms } = data;
  if (refusal !== null && refusal !== "low_confidence" && refusal !== "blocked_question") return null;
  if (!isRecord(validation) || typeof latency_ms !== "number") return null;
  const { passed, warnings } = validation;
  if (typeof passed !== "boolean" || !Array.isArray(warnings) || !warnings.every(isString)) return null;
  return { type: "done", refusal, validation: { passed, warnings }, latency_ms, usage: isUsage(data.usage) ? data.usage : null, model: isString(data.model) ? data.model : null };
}

/**
 * Turn one server-sent event into a checked chat event.
 *
 * The name comes from the `event:` line, because the server does not repeat it in the data.
 *
 * @param block - Text of the event, without the blank line that ends it.
 * @returns The event, or null when its name, JSON or fields are not what the contract says.
 */
export function parseEvent(block: string): ChatEvent | null {
  let name = "";
  let json = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) name = line.slice("event: ".length);
    else if (line.startsWith("data: ")) json = line.slice("data: ".length);
  }

  const data = parseJson(json);
  if (!isRecord(data)) return null;
  switch (name) {
    case "sources":
      return Array.isArray(data.sources) && data.sources.every(isSource)
        ? { type: "sources", sources: data.sources, model: isString(data.model) ? data.model : null }
        : null;
    case "progress": {
      const { stage, step, steps } = data;
      if ((stage !== "read" && stage !== "combine") || typeof step !== "number" || typeof steps !== "number") return null;
      return { type: "progress", stage, step, steps };
    }
    case "token":
      return isString(data.text) ? { type: "token", text: data.text } : null;
    case "done":
      return toDone(data);
    case "error":
      return toError(data);
    default:
      return null;
  }
}

/**
 * Read the error in the body of a reply that is not 200.
 *
 * @param body - Text of the reply.
 * @returns The error event, or null when the body is not the contract's error JSON.
 */
export function parseErrorBody(body: string): ErrorEvent | null {
  const value = parseJson(body);
  return isRecord(value) ? toError(value.error) : null;
}
