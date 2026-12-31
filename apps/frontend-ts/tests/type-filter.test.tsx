import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { buildHistory, type Exchange } from "../lib/chat-state";
import { offeredTypes } from "../lib/type-filter";
import { done, fakeServer, SETTINGS, STORED, token, wire } from "./fake-server";

const TYPES = ["study", "judgment", "article", "unknown"];
const stored = (...types: string[]) => types.map((document_type, index) => ({ ...STORED, document_id: `id-${index}`, filename: `${index}.pdf`, document_type }));
const reply = (text: string) => token(text) + done();

async function openPage(types: string[], replies: string[] = []) {
  const state = { stored: stored(...types) };
  const server = fakeServer(replies, {
    documents: () => Response.json(state.stored),
    settings: Promise.resolve(Response.json({ ...SETTINGS, document_types: { options: TYPES, suggest: false } })),
  });
  render(<Home />);
  await screen.findByRole("button", { name: `Documents (${types.length})` });
  return { ...server, stored: state };
}
const filter = () => screen.queryByRole("group", { name: "Search only in" });
const box = (name: string) => within(filter()!).getByRole<HTMLInputElement>("checkbox", { name });
async function ask(question: string, answer: string) {
  fireEvent.change(screen.getByLabelText("Question"), { target: { value: question } });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  await screen.findByText(answer);
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("filter by document type", () => {
  it.each([[["judgment"]], [["unknown", "unknown"]], [["judgment", "judgment"]]])("is not shown when all documents have one type: %s", async (types) => {
    await openPage(types);
    expect(filter()).toBeNull();
  });

  it("offers the types of the open collection and sends nothing when none is chosen", async () => {
    const { requests } = await openPage(["article", "judgment", "unknown"], [reply("Yes.")]);
    expect(within(await screen.findByRole("group", { name: "Search only in" })).getAllByRole("checkbox").map((item) => item.closest("label")?.textContent)).toEqual(["Judgment", "Article", "Unknown"]);
    expect(within(filter()!).getByText("None chosen: all documents are searched")).toBeTruthy();
    await ask("Why?", "Yes.");
    expect(requests[0]!.body.settings).not.toHaveProperty("document_types");
    expect(screen.queryByText(/^Searched only/)).toBeNull();
  });

  it("limits the question, and the answer keeps saying so", async () => {
    const { requests } = await openPage(["article", "judgment"], [reply("Yes."), reply("Also.")]);
    fireEvent.click(await screen.findByRole("checkbox", { name: "Judgment" }));
    await ask("Why?", "Yes.");
    expect(requests[0]!.body.settings?.document_types).toEqual(["judgment"]);
    fireEvent.click(box("Judgment"));
    await ask("And?", "Also.");
    expect(screen.getAllByText("Searched only: Judgment")).toHaveLength(1);
  });

  it("sends no earlier answer that may come from other types", async () => {
    const { requests } = await openPage(["article", "judgment"], ["From all.", "From judgments.", "Again."].map(reply));
    await ask("One?", "From all.");
    fireEvent.click(box("Judgment"));
    await ask("Two?", "From judgments.");
    expect(requests[1]!.body.history).toEqual([]);
    await ask("Three?", "Again.");
    expect(requests[2]!.body.history?.map(({ content }) => content)).toEqual(["Two?", "From judgments."]);
  });

  it("names the filter in a refusal", async () => {
    const refusal = token("No.") + wire("done", { refusal: "low_confidence", validation: { passed: true, warnings: [] }, latency_ms: 1 });
    await openPage(["article", "judgment"], [refusal]);
    fireEvent.click(await screen.findByRole("checkbox", { name: "Article" }));
    await ask("Why?", "No.");
    expect(screen.getByText(/Not enough evidence in the chosen document types\. Other documents were not searched\./)).toBeTruthy();
  });

  it("keeps a chosen type whose documents are gone, so the search never widens by itself", async () => {
    const { stored: server } = await openPage(["article", "judgment"]);
    fireEvent.click(await screen.findByRole("checkbox", { name: "Judgment" }));
    server.stored = stored("article");
    fireEvent.click(screen.getByRole("button", { name: "Documents (2)" }));
    fireEvent.click(await screen.findByRole("button", { name: "Delete 1.pdf" }));
    fireEvent.click(await screen.findByRole("button", { name: "Delete 1.pdf now" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Documents (1)" })).toBeTruthy());
    expect(box("Judgment").checked).toBe(true);
  });
});

describe("rules of the filter", () => {
  it("counts a type that is no longer offered as unknown", () => {
    expect(offeredTypes(stored("recipe", "study"), TYPES, [])).toEqual(["study", "unknown"]);
    expect(offeredTypes(stored("recipe", "unknown"), TYPES, [])).toEqual([]);
    expect(offeredTypes([], TYPES, ["study"])).toEqual(["study"]);
    expect(offeredTypes(stored("study", "article"), [], [])).toEqual([]);
  });

  it("keeps history of the same types or fewer", () => {
    const made = (id: number, types: string[] | null): Exchange => ({ id, question: `q${id}`, summaryOf: null, types, progress: null, answer: `a${id}`, sources: [], state: "done", refusal: null, validation: null, latencyMs: null, usage: null, model: null, error: null });
    const all = [made(1, null), made(2, ["study"]), made(3, ["study", "article"]), made(4, ["judgment"])];
    const limits = { history_items: 20, history_item_chars: 100 };
    const asked = (types: string[] | null) => buildHistory(all, limits, types).filter(({ role }) => role === "user").map(({ content }) => content);
    expect(asked(null)).toEqual(["q1", "q2", "q3", "q4"]);
    expect(asked(["article", "study"])).toEqual(["q2", "q3"]);
    expect(asked(["study"])).toEqual(["q2"]);
  });
});
