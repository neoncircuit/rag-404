import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, fakeServer, STATUS, token, wire } from "./fake-server";

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const menuButton = () => screen.getByRole("button", { name: /^AI model: / });
const list = () => screen.queryByRole("group", { name: "Models" });
const choice = (name: RegExp) => within(list()!).getByRole("button", { name });
const failure = (status: number, code: string, message: string) => Response.json({ error: { code, message } }, { status });
const SUCCESS = { passed: true, warnings: [] };

async function open(...options: Parameters<typeof fakeServer>) {
  const server = fakeServer(...options);
  render(<Home />);
  await screen.findByText(/4 chunks/);
  await screen.findByRole("button", { name: /^Documents \(/ });
  return server;
}
async function ask(question: string, answer: string) {
  fireEvent.change(screen.getByLabelText("Question"), { target: { value: question } });
  click("Send");
  await screen.findByText(answer);
  await screen.findByRole("button", { name: "Send" });
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("the model menu", () => {
  it("lists the installed models with their size, and marks the used and the tested one", async () => {
    await open([]);
    await screen.findByRole("button", { name: "AI model: qwen2.5:7b" });
    expect(menuButton().getAttribute("aria-expanded")).toBe("false");
    expect(list()).toBeNull();
    fireEvent.click(menuButton());
    expect(menuButton().getAttribute("aria-expanded")).toBe("true");
    expect(choice(/^qwen2.5:7b/).textContent).toBe("qwen2.5:7b4.4 GB · tested · in use");
    expect(choice(/^qwen2.5:7b/).getAttribute("aria-current")).toBe("true");
    expect(choice(/^llama3.2:3b/).textContent).toBe("llama3.2:3b1.9 GB · not tested");
    expect(within(list()!).getByText("Installed AI models (LLMs). The one in use writes your answers and summaries.")).toBeTruthy();
    click("Settings");
    expect(screen.queryByLabelText("Model")).toBeNull();
  });

  it("closes with Escape, a click elsewhere and a second click", async () => {
    await open([]);
    fireEvent.click(menuButton());
    fireEvent.keyDown(choice(/^llama/), { key: "Escape" });
    expect(list()).toBeNull();
    expect(document.activeElement).toBe(menuButton());
    fireEvent.click(menuButton());
    fireEvent.pointerDown(document.body);
    expect(list()).toBeNull();
    fireEvent.click(menuButton());
    fireEvent.pointerDown(choice(/^llama/));
    expect(list()).not.toBeNull();
    fireEvent.click(menuButton());
    expect(list()).toBeNull();
  });

  it("switches, blocks everything else meanwhile, and warns about a model that was not tested", async () => {
    let finish: (reply: Response) => void = () => undefined;
    const models = { current: "qwen2.5:7b", models: [{ name: "llama3.2:3b", size_gb: 1.88, tested: false }, { name: "qwen2.5:7b", size_gb: 4.36, tested: true }] };
    const library = (method: string) => (method === "PUT" ? new Promise<Response>((resolve) => (finish = resolve)) : Response.json(models));
    await open([token("yes") + done()], { library });
    fireEvent.click(menuButton());
    fireEvent.click(choice(/^llama/));
    expect(list()).toBeNull();
    expect(await screen.findByText(/^Changing the model\./)).toBeTruthy();
    expect(menuButton().getAttribute("aria-disabled")).toBe("true");
    models.current = "llama3.2:3b";
    await act(async () => finish(Response.json({ current: "llama3.2:3b" })));
    expect(await screen.findByRole("button", { name: "AI model: llama3.2:3b" })).toBeTruthy();
    expect(screen.getByText(/The first answer takes longer/)).toBeTruthy();
    expect(screen.getByText(/llama3.2:3b was not tested with this app/)).toBeTruthy();
    await ask("q", "yes");
    expect(screen.queryByText(/The first answer takes/)).toBeNull();
    expect(screen.getByText(/llama3.2:3b was not tested with this app/)).toBeTruthy();
  });

  it("does nothing for the model in use", async () => {
    const library = vi.fn(() => Response.json({ current: "a:1b", models: [{ name: "a:1b", size_gb: 1, tested: true }] }));
    await open([], { library });
    await screen.findByRole("button", { name: "AI model: a:1b" });
    const reads = library.mock.calls.length;
    fireEvent.click(menuButton());
    fireEvent.click(choice(/^a:1b/));
    expect(list()).toBeNull();
    expect(library.mock.calls.length).toBe(reads);
  });

  it("says when the model was not changed, and when the used one is not installed", async () => {
    const library = (method: string) =>
      method === "PUT" ? failure(503, "llm_unavailable", "Ollama is not running.") : Response.json({ current: "gone:1b", models: [{ name: "a:1b", size_gb: 1, tested: true }] });
    await open([], { library });
    await screen.findByRole("button", { name: "AI model: gone:1b" });
    expect(screen.getByText("gone:1b is not installed. Choose another model.")).toBeTruthy();
    fireEvent.click(menuButton());
    fireEvent.click(choice(/^a:1b/));
    expect((await screen.findByRole("alert")).textContent).toBe("The model was not changed. Ollama is not running.");
  });

  it("does not show an unreadable list as empty, and reads it again", async () => {
    let isDown = true;
    const library = () => (isDown ? failure(503, "llm_unavailable", "Ollama is not running.") : Response.json({ current: "a:1b", models: [{ name: "a:1b", size_gb: 1, tested: true }] }));
    await open([], { library });
    fireEvent.click(menuButton());
    expect((await screen.findByRole("alert")).textContent).toContain("The models could not be read. Ollama is not running.");
    isDown = false;
    click("Try again");
    expect(await screen.findByRole("button", { name: "AI model: a:1b" })).toBeTruthy();
    expect(choice(/^a:1b/)).toBeTruthy();
  });

  it("is there in the comparison too", async () => {
    await open([], { status: { ...STATUS, compare: true } });
    click("Compare");
    const view = within(screen.getByRole("region", { name: "Compare" }));
    fireEvent.click(view.getByRole("button", { name: "AI model: qwen2.5:7b" }));
    expect(view.getByRole("group", { name: "Models" })).toBeTruthy();
  });
});

describe("the model of an answer", () => {
  it("stays with the answer after a switch, and a refusal has none", async () => {
    const refused = token("No.") + wire("done", { refusal: "low_confidence", validation: SUCCESS, latency_ms: 40, model: null });
    await open([token("one") + done(SUCCESS, "qwen2.5:7b"), token("two") + done(SUCCESS, "llama3.2:3b"), refused]);
    await ask("a?", "one");
    await ask("b?", "two");
    await ask("c?", "No.");
    expect(screen.getByText(/The AI model was not asked to write an answer\./)).toBeTruthy();
    expect(screen.getAllByText(/^Written by/).map(({ textContent }) => textContent)).toEqual(["Written by the AI model qwen2.5:7b · 0.0 s", "Written by the AI model llama3.2:3b · 0.0 s"]);
  });

  it("stands in both answers of the comparison, without the time of the heading", async () => {
    const reply = (text: string) => token(text) + done(SUCCESS, "qwen2.5:7b");
    await open([reply("One"), reply("Two")], { status: { ...STATUS, compare: true } });
    click("Compare");
    const view = within(screen.getByRole("region", { name: "Compare" }));
    fireEvent.change(view.getByLabelText("Question"), { target: { value: "q" } });
    fireEvent.click(view.getByRole("button", { name: "Send" }));
    await view.findByText("Two");
    expect((await view.findAllByText("Written by the AI model qwen2.5:7b")).length).toBe(2);
  });
});
