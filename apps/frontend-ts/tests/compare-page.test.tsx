import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, fakeServer, openReply, STATUS, token, wire } from "./fake-server";

const READY = { ...STATUS, collection: "demo", compare: true };
const SOURCE = { index: 1, filename: "case.pdf", page: 3, score: 0.57, snippet: "s", ocr_backend: null, region: null };
const answer = (text: string, latency_ms: number) =>
  wire("sources", { sources: [SOURCE] }) + token(text) + wire("done", { refusal: null, validation: { passed: true, warnings: [] }, latency_ms });

const view = () => screen.getByRole("region", { name: "Compare" });
const openCompare = async () => {
  render(<Home />);
  fireEvent.click(await screen.findByRole("button", { name: "Compare" }));
};
const ask = (question = "Why?") => {
  fireEvent.change(within(view()).getByLabelText("Question"), { target: { value: question } });
  fireEvent.click(within(view()).getByRole("button", { name: "Send" }));
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("compare view", () => {
  it.each([false, undefined])("is not offered without a matching copy (%s)", async (compare) => {
    fakeServer([], { status: { ...STATUS, compare } });
    render(<Home />);
    await screen.findByText("qwen2.5:7b · 4 chunks");
    expect(screen.queryByRole("button", { name: "Compare" })).toBeNull();
  });

  it("shows both answers with sources and time, one after the other", async () => {
    const [basic, full] = [openReply(), openReply()];
    const { requests } = fakeServer([basic.response, full.response], { status: READY });
    await openCompare();
    fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    fireEvent.change(screen.getByLabelText("Domain"), { target: { value: "legal" } });
    ask();
    expect(await within(view()).findByText("Starts when basic is done.")).toBeTruthy();
    expect(requests).toHaveLength(1);
    act(() => basic.send(answer("From basic. [1]", 3480)));
    await waitFor(() => expect(requests).toHaveLength(2));
    act(() => full.send(answer("From full. [1]", 8210)));
    await within(view()).findByText("From full. [1]");

    expect(requests.map(({ url, body }) => [url, body])).toEqual([
      ["/api/compare", { question: "Why?", setup: "basic", domain: "legal" }],
      ["/api/compare", { question: "Why?", setup: "full", domain: "legal" }],
    ]);
    expect(requests.map(({ headers }) => (headers as Record<string, string>)["X-Collection"])).toEqual(["demo", "demo"]);
    expect(await within(view()).findByRole("heading", { name: "full · 8.2 s" })).toBeTruthy();
    expect(within(view()).getByRole("heading", { name: "basic · 3.5 s" })).toBeTruthy();
    expect(within(view()).getAllByText(/case\.pdf · page 3 · score 0\.57/)).toHaveLength(2);
  });

  it("stops both answers", async () => {
    const { requests } = fakeServer([openReply().response], { status: READY });
    await openCompare();
    ask();
    await waitFor(() => expect(requests).toHaveLength(1));
    fireEvent.click(within(view()).getByRole("button", { name: "Stop" }));
    expect(await within(view()).findByText("Stopped. This answer is incomplete.")).toBeTruthy();
    expect(within(view()).getByText("Not started.")).toBeTruthy();
    expect(requests).toHaveLength(1);
    expect(requests[0]?.signal?.aborted).toBe(true);
  });

  it("asks both again after a failure, and does not start full before", async () => {
    const failed = wire("error", { code: "internal", message: "It failed." });
    const { requests } = fakeServer([failed, answer("One", 1), answer("Two", 1)], { status: READY });
    await openCompare();
    ask();
    await within(view()).findByText("It failed.");
    expect(requests).toHaveLength(1);
    fireEvent.click(within(view()).getByRole("button", { name: "Ask again" }));
    await within(view()).findByText("Two");
    expect(requests.map(({ body }) => body.question)).toEqual(["Why?", "Why?", "Why?"]);
  });

  it("goes on after a refusal of basic", async () => {
    const refused = wire("sources", { sources: [] }) + token("No.") + wire("done", { refusal: "low_confidence", validation: { passed: true, warnings: [] }, latency_ms: 40 });
    fakeServer([refused, answer("Two", 1)], { status: READY });
    await openCompare();
    ask();
    await within(view()).findByText("Two");
    expect(within(view()).getByText("404: answer not found")).toBeTruthy();
  });

  it("keeps the result while another view is open, and blocks the chat meanwhile", async () => {
    const basic = openReply();
    fakeServer([basic.response, answer("Two", 1), done()], { status: READY });
    await openCompare();
    ask();
    await within(view()).findByText("Searching your documents…");
    fireEvent.click(screen.getByRole("button", { name: "Chat" }));
    expect(screen.getByText("Comparing two answers. You can send your question when this is done.")).toBeTruthy();
    act(() => basic.send(answer("One", 1)));
    await waitFor(() => expect(screen.queryByText(/^Comparing two answers/)).toBeNull());
    fireEvent.click(screen.getByRole("button", { name: "Compare" }));
    expect(within(view()).getByText("One")).toBeTruthy();
    expect(within(view()).getByText("Two")).toBeTruthy();
  });

  it("closes when the copy is gone, and clears answers of another collection", async () => {
    const { state } = fakeServer([answer("One", 1), answer("Two", 1), done()], { status: READY });
    await openCompare();
    ask();
    await within(view()).findByText("Two");
    state.status = { ...READY, collection: "work", compare: false };
    ask(); // The next status is read after an answer
    await waitFor(() => expect(screen.queryByRole("button", { name: "Compare" })).toBeNull());
    expect(screen.queryByRole("region", { name: "Compare" })).toBeNull();
    state.status = { ...READY, collection: "work" };
    fireEvent.change(screen.getByLabelText("Question"), { target: { value: "x" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(await screen.findByRole("button", { name: "Compare" }));
    expect(within(view()).queryByText("Two")).toBeNull();
    expect(within(view()).queryByRole("article")).toBeNull();
  });
});
