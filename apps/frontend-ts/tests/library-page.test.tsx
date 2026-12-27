import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, fakeServer, openReply, STATUS, STORED, token, wire } from "./fake-server";

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const isOff = (name: string) => screen.getByRole("button", { name }).getAttribute("aria-disabled") === "true";
const pick = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const failure = (status: number, code: string, message: string) => Response.json({ error: { code, message } }, { status });
const progress = (stage: string, step: number, steps: number) => wire("progress", { stage, step, steps });

async function open(section: "Documents" | "Settings", ...options: Parameters<typeof fakeServer>) {
  const server = fakeServer(...options);
  render(<Home />);
  await screen.findByText(/4 chunks/);
  await screen.findByRole("button", { name: /^Documents \(/ });
  click(new RegExp(`^${section}`));
  await screen.findByLabelText(section === "Documents" ? "Collection" : "Model");
  return server;
}
async function ask(question: string, answer: string) {
  pick("Question", question);
  click("Send");
  await screen.findByText(answer);
  await screen.findByRole("button", { name: "Send" });
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("summaries", () => {
  it("shows the progress, the text and a note, and sends the summary with the next question", async () => {
    const reply = openReply();
    const { requests } = await open("Documents", [reply.response, token("yes") + done()]);
    click("Summarise case.pdf");
    expect(await screen.findByText("Preparing the summary…")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Summary of case.pdf" })).toBeTruthy();
    act(() => reply.send(wire("sources", { sources: [] }) + progress("read", 3, 12)));
    expect(await screen.findByText("Reading section 3 of 12…")).toBeTruthy();
    act(() => reply.send(progress("combine", 1, 2)));
    expect(await screen.findByText("Combining part 1 of 2…")).toBeTruthy();
    act(() => reply.send(token("The claim fails.") + done({ passed: true, warnings: ["1 part was left out"] })));
    expect(await screen.findByText("The claim fails.")).toBeTruthy();
    expect((await screen.findByRole("note")).textContent).toBe("Note: 1 part was left out");
    expect(requests[0]?.url).toBe("/api/documents/id-1/summary");
    await ask("Why?", "yes");
    expect(requests[1]?.body.history).toEqual([
      { role: "user", content: "Summary of case.pdf" }, { role: "assistant", content: "The claim fails." },
    ]);
  });

  it("can be stopped", async () => {
    const { requests } = await open("Documents", [openReply().response]);
    click("Summarise case.pdf");
    await waitFor(() => expect(requests).toHaveLength(1));
    expect(isOff("Summarise case.pdf")).toBe(true);
    click("Stop");
    expect(await screen.findByText("Stopped. This summary is incomplete.")).toBeTruthy();
    expect(requests[0]?.signal?.aborted).toBe(true);
  });

  it("tries the same document again, not a question with its title", async () => {
    const { requests } = await open("Documents", [failure(404, "not_found", "Document not found."), token("text") + done({ passed: false, warnings: ["x"] })]);
    click("Summarise case.pdf");
    expect(await screen.findByText("Document not found.")).toBeTruthy();
    click("Try again");
    expect(await screen.findByText("Safety warning. Check this summary against the document.")).toBeTruthy();
    expect(requests.map(({ url }) => url)).toEqual(["/api/documents/id-1/summary", "/api/documents/id-1/summary"]);
  });
});

describe("collections", () => {
  it("opens another one, reads its documents, and sends no earlier answers", async () => {
    let reads = 0;
    const documents = () => Response.json(++reads === 1 ? [STORED] : []);
    const { requests, state } = await open("Documents", [token("one") + done(), token("two") + done(), token("three") + done()], { documents });
    await ask("first?", "one");
    pick("Collection", "work");
    expect(reads).toBe(1);
    state.status = { ...STATUS, collection: "work" };
    click("Open");
    expect(await screen.findByText("Collection work is open.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Documents (0)" })).toBeTruthy();
    expect(await screen.findByText("qwen2.5:7b · 4 chunks · collection work")).toBeTruthy();
    expect(screen.queryByText("one")).toBeNull();
    await ask("second?", "two");
    await ask("third?", "three");
    expect(requests[1]?.body.history).toEqual([]);
    expect(requests[2]?.body.history?.map(({ content }) => content)).toEqual(["second?", "two"]);
  });

  it("keeps an answer that starts before the status names the new collection", async () => {
    const { requests, state } = await open("Documents", [token("one") + done(), token("two") + done()]);
    pick("Collection", "work");
    click("Open");
    await screen.findByText("Collection work is open.");
    state.status = { ...STATUS, collection: "work" };
    await ask("first?", "one");
    await screen.findByText(/collection work$/);
    await ask("second?", "two");
    expect(requests[1]?.body.history).toHaveLength(2);
  });

  it("notices that a restarted server opened another one", async () => {
    let reads = 0;
    const documents = () => (reads++, Response.json([STORED]));
    const { requests, state } = await open("Documents", [token("one") + done(), token("two") + done()], { documents, status: { ...STATUS, collection: "work" } });
    state.status = STATUS;
    await ask("first?", "one");
    await waitFor(() => expect(reads).toBe(2));
    expect(screen.getByText("This chat belongs to collection work, which is not open.")).toBeTruthy();
    click("New chat");
    await ask("second?", "two");
    expect(requests[1]?.body.history).toEqual([]);
  });

  it("names the collection it shows, and asks nothing in another one that the server has open", async () => {
    const calls: { method: string; collection: unknown }[] = [];
    const moved = () => failure(409, "collection_changed", "Another collection was opened.");
    const documents = (method: string, _url: string, init?: RequestInit) => {
      if (method === "GET") return Response.json([STORED]);
      calls.push({ method, collection: new Headers(init?.headers).get("X-Collection") });
      return moved();
    };
    const work = { ...STATUS, collection: "work" };
    const { requests, state } = await open("Documents", [token("one") + done(), moved(), moved(), token("two") + done()], { documents, status: work });
    const sent = (index: number) => new Headers(requests[index]?.headers).get("X-Collection");
    await ask("first?", "one");
    fireEvent.change(screen.getByLabelText("Choose files"), { target: { files: [new File(["x"], "a.txt"), new File(["y"], "b.txt")] } });
    click("Add");
    expect(await screen.findByText("Another collection was opened.")).toBeTruthy();
    expect(calls).toEqual([{ method: "POST", collection: "work" }]);
    click("Delete case.pdf");
    click("Delete case.pdf now");
    await waitFor(() => expect(calls[1]).toEqual({ method: "DELETE", collection: "work" }));
    click("Cancel");
    await waitFor(() => expect(isOff("Summarise case.pdf")).toBe(false));
    click("Summarise case.pdf");
    await waitFor(() => expect(requests).toHaveLength(2));
    await waitFor(() => expect(isOff("Summarise case.pdf")).toBe(false));
    state.status = STATUS;
    pick("Question", "second?");
    click("Send");
    await screen.findByText("qwen2.5:7b · 4 chunks");
    expect([sent(0), sent(1), sent(2)]).toEqual(["work", "work", "work"]);
    click("Ask again");
    expect(requests).toHaveLength(3);
    click("New chat");
    await ask("second?", "two");
    expect([sent(3), requests[3]?.body.history]).toEqual(["default", []]);
  });

  it("creates one with Enter and opens it, but sends no wrong name", async () => {
    await open("Documents", []);
    for (const name of ["ab", "with space", "-abc", "abc."]) {
      pick("New collection", name);
      expect(isOff("Create"), name).toBe(true);
    }
    pick("New collection", " client.a ");
    fireEvent.submit(screen.getByLabelText("New collection"));
    expect(await screen.findByText("Collection client.a was created and is open.")).toBeTruthy();
    expect((screen.getByLabelText("Collection") as HTMLSelectElement).value).toBe("client.a");
    expect((screen.getByLabelText("New collection") as HTMLInputElement).value).toBe("");
  });

  it("deletes one after the second click, and never the open one", async () => {
    await open("Documents", []);
    expect(isOff("Delete collection")).toBe(true);
    pick("Collection", "work");
    click("Delete collection");
    expect(document.activeElement?.textContent).toBe("Cancel");
    click("Delete collection");
    expect(await screen.findByText("Collection work was deleted.")).toBeTruthy();
    expect(within(screen.getByLabelText("Collection")).getAllByRole("option")).toHaveLength(1);
  });

  it("says why a change failed, and that the list could not be read", async () => {
    let isDown = true;
    const library = (method: string) => {
      if (method === "POST") return failure(409, "exists", "This collection exists already.");
      return isDown ? failure(500, "internal", "Broken.") : Response.json({ current: "default", collections: ["default"] });
    };
    fakeServer([], { library });
    render(<Home />);
    fireEvent.click(await screen.findByRole("button", { name: "Documents (1)" }));
    expect((await screen.findByRole("alert")).textContent).toContain("The collections could not be read. Broken.");
    isDown = false;
    click("Try again");
    await screen.findByLabelText("Collection");
    pick("New collection", "work");
    click("Create");
    expect((await screen.findByRole("alert")).textContent).toBe("This collection exists already.");
  });

  it("deletes all documents, and stops at the first failure", async () => {
    let stored = ["a", "b", "c"].map((name) => ({ ...STORED, document_id: name, filename: `${name}.txt` }));
    const calls: string[] = [];
    await open("Documents", [], {
      documents: (method, url) => {
        if (method === "GET") return Response.json(stored);
        calls.push(url);
        if (url.endsWith("b") && calls.length === 2) return failure(500, "internal", "Broken.");
        stored = stored.filter(({ document_id }) => !url.endsWith(document_id));
        return new Response(null, { status: 204 });
      },
    });
    click("Delete all");
    expect(screen.getByText("Delete all 3 documents of this collection?")).toBeTruthy();
    click("Delete all");
    expect((await screen.findByRole("alert")).textContent).toBe("b.txt was not deleted. Broken.");
    expect(calls).toHaveLength(2);
    await screen.findByRole("button", { name: "Documents (2)" });
    click("Delete all");
    click("Delete all");
    expect(await screen.findByText("Nothing is stored yet.")).toBeTruthy();
  });
});

describe("model and settings", () => {
  it("switches the model, and blocks everything else meanwhile", async () => {
    let finish: (reply: Response) => void = () => undefined;
    const models = { current: "qwen2.5:7b", models: [{ name: "llama3.2:3b", size_gb: 1.88 }, { name: "qwen2.5:7b", size_gb: 4.36 }] };
    const library = (method: string) => (method === "PUT" ? new Promise<Response>((resolve) => (finish = resolve)) : Response.json(models));
    await open("Settings", [], { library });
    expect(isOff("Use this model")).toBe(true);
    expect(screen.getByRole("option", { name: "qwen2.5:7b · 4.4 GB (in use)" })).toBeTruthy();
    pick("Model", "llama3.2:3b");
    click("Use this model");
    expect(await screen.findByText(/^Changing the model\./)).toBeTruthy();
    pick("Question", "q");
    expect(screen.getByRole("button", { name: "Send" }).hasAttribute("disabled")).toBe(true);
    await act(async () => finish(Response.json({ current: "llama3.2:3b" })));
    expect(await screen.findByText(/^llama3.2:3b is used now\. The first answer can take a minute or two/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Send" }).hasAttribute("disabled")).toBe(false);
  });

  it("says when the model was not changed, and names one that is not installed", async () => {
    const library = (method: string) =>
      method === "PUT" ? failure(503, "llm_unavailable", "Ollama is not running.") : Response.json({ current: "gone:1b", models: [{ name: "a:1b", size_gb: 1 }] });
    await open("Settings", [], { library });
    expect(screen.getByRole("option", { name: "gone:1b (not installed)" })).toBeTruthy();
    pick("Model", "a:1b");
    click("Use this model");
    expect((await screen.findByRole("alert")).textContent).toBe("The model was not changed. Ollama is not running.");
  });

  it("does not show an unreadable list as empty", async () => {
    fakeServer([], { library: () => failure(503, "llm_unavailable", "Ollama is not running.") });
    render(<Home />);
    await screen.findByText(/4 chunks/);
    click("Settings");
    expect((await screen.findByRole("alert")).textContent).toContain("The models could not be read. Ollama is not running.");
    expect(screen.queryByLabelText("Model")).toBeNull();
  });

  it("sends only changed values, and none after the reset", async () => {
    const { requests } = await open("Settings", [token("one") + done(), token("two") + done(), token("three") + done()]);
    expect(screen.getByText("Memory: 4.0 of 8.0 GB free")).toBeTruthy();
    await ask("a?", "one");
    pick("Temperature", "0.9");
    pick("Text parts per question", "2");
    pick("Least match", "0.5");
    pick("Least match", "0.3");
    await ask("b?", "two");
    click("Back to the defaults");
    expect((screen.getByLabelText("Temperature") as HTMLInputElement).value).toBe("0.2");
    await ask("c?", "three");
    expect(requests.map(({ body }) => body.settings)).toEqual([
      { domain: "default" }, { domain: "default", temperature: 0.9, n_results: 2 }, { domain: "default" },
    ]);
  });
});
