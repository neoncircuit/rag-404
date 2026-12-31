import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { AnswerMetrics } from "../components/AnswerMetrics";
import type { TokenUsage } from "../lib/api-types";
import { parseEvent } from "../lib/chat-events";
import { chatReducer } from "../lib/chat-state";

const USAGE: TokenUsage = { calls: 1, read_tokens: 1450, written_tokens: 120, tokens_per_second: 45.3, context_used: 1570, context_size: 4096, context_cut: false };
const DONE = { refusal: null, validation: { passed: true, warnings: [] }, latency_ms: 2300, model: null };
afterEach(cleanup);

const parse = (data: object) => parseEvent(`event: done\ndata: ${JSON.stringify(data)}`);

const figure = (label: string) => screen.getByText(label).closest("div")?.textContent;

test("shows each figure with its label and unit", () => {
  render(<AnswerMetrics usage={USAGE} latencyMs={2300} />);
  expect(figure("Read")).toContain("1,450 tokens");
  expect(figure("Written")).toContain("120 tokens");
  expect(figure("Writing speed")).toContain("45 tokens/s");
  expect(figure("Time")).toContain("2.3 s");
  expect(screen.getByText("1,570 of 4,096 tokens · 38%")).toBeTruthy();
  const bar = screen.getByRole("meter", { name: "Context window" });
  expect(bar.getAttribute("aria-valuenow")).toBe("1570");
  expect(bar.getAttribute("aria-valuemax")).toBe("4096");
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.queryByText(/model calls/)).toBeNull();
});

test("says how many times the model was asked, if more than once", () => {
  render(<AnswerMetrics usage={{ ...USAGE, calls: 2 }} latencyMs={2300} />);
  expect(screen.getByText("in 2 model calls")).toBeTruthy();
});

test("names a nearly full context in words, not only by colour", () => {
  render(<AnswerMetrics usage={{ ...USAGE, context_used: 3700 }} latencyMs={2300} />);
  expect(screen.getByText("3,700 of 4,096 tokens · 90% · nearly full")).toBeTruthy();
});

test("warns when text was cut", () => {
  render(<AnswerMetrics usage={{ ...USAGE, context_used: 4096, context_cut: true }} latencyMs={2300} />);
  expect(within(screen.getByRole("alert")).getByText(/did not fit/)).toBeTruthy();
  expect(screen.getByText("4,096 of 4,096 tokens · 100%")).toBeTruthy();
});

test("leaves out what is not known", () => {
  render(<AnswerMetrics usage={{ ...USAGE, tokens_per_second: null, context_size: null }} latencyMs={null} />);
  expect(screen.queryByText("Writing speed")).toBeNull();
  expect(screen.queryByText("Time")).toBeNull();
  expect(screen.queryByRole("meter")).toBeNull();
});

test("keeps the counts of the done event", () => {
  const event = parse({ ...DONE, usage: USAGE });
  expect(event).toEqual({ type: "done", ...DONE, usage: USAGE });
  const [exchange] = chatReducer(chatReducer([], { type: "start", id: 1, question: "q", summaryOf: null }), { ...DONE, type: "done", id: 1, usage: USAGE });
  expect(exchange?.usage).toEqual(USAGE);
});

test.each([undefined, null, "many", { ...USAGE, read_tokens: "1" }, { ...USAGE, context_size: "big" }, { ...USAGE, context_cut: 1 }])(
  "a missing or broken count does not lose the answer (%j)",
  (usage) => {
    expect(parse({ ...DONE, usage })).toEqual({ type: "done", ...DONE, usage: null });
  },
);
