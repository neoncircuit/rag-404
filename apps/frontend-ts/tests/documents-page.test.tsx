import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, type Documents, fakeServer, openReply, STATUS, STORED, token } from "./fake-server";

const busy = () => Response.json({ error: { code: "busy", message: "x" } }, { status: 409 });
const unreadable = () => Response.json({ error: { code: "extraction_failed", message: "No text found." } }, { status: 422 });
const PREVIEW = { filename: "x", text: "<b>First</b> words", characters: 5000, pages: 12, quality: { status: "warning", message: "Little text." } };

/** Server with a store in memory. `add` can answer an upload differently. */
function store(add: (name: string, call: number) => Response | Promise<Response> | undefined = () => undefined, stored = [STORED]) {
  const state = { stored: [...stored], sent: [] as string[], open: 0, mostOpen: 0, calls: [] as string[] };
  const documents: Documents = async (method, url, init) => {
    state.calls.push(`${method} ${url}`);
    if (method === "GET") return Response.json(state.stored);
    if (method === "DELETE") {
      state.stored = state.stored.filter(({ document_id }) => !url.endsWith(document_id));
      return new Response(null, { status: 204 });
    }
    const name = decodeURIComponent(new Headers(init?.headers).get("X-Filename") ?? "");
    if (url.endsWith("/preview")) return Response.json(PREVIEW);
    state.sent.push(name);
    state.mostOpen = Math.max(state.mostOpen, ++state.open);
    const special = await add(name, state.sent.length);
    await new Promise((resolve) => setTimeout(resolve, 2));
    state.open -= 1;
    if (special) return special;
    state.stored = [...state.stored, { ...STORED, document_id: name, filename: name, chunk_count: 1 }];
    return Response.json({ filename: name, chunks_created: 1, seconds: 0.1 });
  };
  return { state, documents };
}

async function openPage(documents: Documents, replies: Parameters<typeof fakeServer>[0] = []) {
  const server = fakeServer(replies, { documents });
  render(<Home />);
  const toggle = await screen.findByRole("button", { name: /Documents \(\d+\)/ });
  if (toggle.getAttribute("aria-expanded") === "false") fireEvent.click(toggle);
  await screen.findByText(".pdf, .txt, .md or .docx, up to 50 MB each");
  return server;
}
const textFile = (name: string) => new File(["text"], name);
const choose = (...files: File[]) => fireEvent.change(screen.getByLabelText("Choose files"), { target: { files } });
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const isOff = (name: string | RegExp) => {
  const button = screen.getByRole("button", { name });
  return button.getAttribute("aria-disabled") === "true" || button.hasAttribute("disabled");
};
/** Text of each chosen file. */
const lines = () => within(screen.getByRole("list", { name: "Chosen files" })).getAllByRole("listitem").map((item) => item.querySelector("div")?.textContent ?? "");
const storedNames = () => within(screen.getByRole("list", { name: "Stored documents" })).getAllByRole("listitem").map((item) => item.textContent);

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("documents section", () => {
  it("is closed when something is stored, and opens by itself when nothing is", async () => {
    fakeServer([], { documents: store().documents });
    render(<Home />);
    expect((await screen.findByRole("button", { name: "Documents (1)" })).getAttribute("aria-expanded")).toBe("false");
    cleanup();
    const { documents } = store(undefined, []);
    fakeServer([], { documents, status: { ...STATUS, chunks: 0 } });
    render(<Home />);
    expect((await screen.findByRole("button", { name: "Documents (0)" })).getAttribute("aria-expanded")).toBe("true");
    expect(await screen.findByText("No documents yet. Add one under Documents.")).toBeTruthy();
    choose(textFile("a.txt"));
    click("Add");
    await waitFor(() => expect(lines()[0]).toContain("Added · 1 chunk"));
    expect((await screen.findByRole("button", { name: "Documents (1)" })).getAttribute("aria-expanded")).toBe("true");
  });

  it("says that the list cannot be read, and tries again", async () => {
    let isDown = true;
    fakeServer([], { documents: () => (isDown ? Response.json({}) : Response.json([STORED])) });
    render(<Home />);
    fireEvent.click(await screen.findByRole("button", { name: "Documents" }));
    expect((await screen.findByRole("alert")).textContent).toContain("could not be read");
    expect(screen.queryByText("Nothing is stored yet.")).toBeNull();
    isDown = false;
    click("Try again");
    await waitFor(() => expect(storedNames()[0]).toContain("case.pdf"));
    expect(document.activeElement?.textContent).toBe("Stored documents");
  });

  it("sends files one at a time and in order, and one failure does not stop the rest", async () => {
    const { state, documents } = store((name) => (name === "b.txt" ? unreadable() : undefined));
    await openPage(documents);
    choose(textFile("a.txt"), textFile("b.txt"), textFile("c.txt"));
    click("Add");
    await waitFor(() => expect(lines()[2]).toContain("Added · 1 chunk"));
    expect(state.sent).toEqual(["a.txt", "b.txt", "c.txt"]);
    expect(state.mostOpen).toBe(1);
    expect(lines()[1]).toContain("Failed: No text found.");
    await waitFor(() => expect(storedNames()).toHaveLength(3));
    expect(screen.getByRole("button", { name: "Documents (3)" })).toBeTruthy();
  });

  it("never sends a wrong type or a file that is too large", async () => {
    const { state, documents } = store();
    await openPage(documents);
    const large = textFile("large.pdf");
    Object.defineProperty(large, "size", { value: 50 * 1024 * 1024 + 1 });
    choose(textFile("a.exe"), large, textFile("GOOD.PDF"));
    expect(lines()[0]).toContain("Failed: Only .pdf, .txt, .md or .docx files can be added.");
    expect(lines()[1]).toContain("Failed: The file is larger than 50 MB.");
    click("Add");
    await waitFor(() => expect(lines()[2]).toContain("Added"));
    expect(state.sent).toEqual(["GOOD.PDF"]);
  });

  it("tries a failed file again, and takes a waiting one off the list", async () => {
    let finish: () => void = () => undefined;
    const { state, documents } = store((name, call) => {
      if (name === "b.txt") return unreadable();
      return call === 1 ? new Promise((resolve) => (finish = () => resolve(unreadable()))) : undefined;
    });
    await openPage(documents);
    choose(textFile("a.txt"), textFile("b.txt"));
    click("Add");
    await waitFor(() => expect(lines()[0]).toContain("Adding…"));
    expect(isOff("Take off the list: a.txt")).toBe(true);
    click("Take off the list: b.txt");
    expect(document.activeElement).toBe(screen.getByLabelText("Choose files"));
    await act(async () => finish());
    await waitFor(() => expect(isOff("Try again: a.txt")).toBe(false));
    screen.getByRole("button", { name: "Try again: a.txt" }).focus();
    click("Try again: a.txt");
    expect(document.activeElement?.tagName).toBe("LI");
    await waitFor(() => expect(lines()).toEqual([expect.stringContaining("Added")]));
    expect(state.sent).toEqual(["a.txt", "a.txt"]);
  });

  it("keeps every file when the app is busy", async () => {
    const { state, documents } = store((_name, call) => (call === 1 ? busy() : undefined));
    await openPage(documents);
    choose(textFile("a.txt"), textFile("b.txt"));
    click("Add");
    expect((await screen.findByRole("alert")).textContent).toBe("The app is busy. Try again in a moment.");
    expect(state.sent).toEqual(["a.txt"]);
    expect(lines().every((line) => line.includes("Ready"))).toBe(true);
    await waitFor(() => expect(isOff("Add")).toBe(false));
    click("Add");
    await waitFor(() => expect(lines()[1]).toContain("Added"));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("shows names and previews with markup as text", async () => {
    await openPage(store().documents);
    choose(textFile("<img src=x>.txt"));
    click(/^Preview of/);
    const text = await screen.findByRole("region", { name: /^Start of/ });
    expect(text.textContent).toBe("<b>First</b> words…");
    expect(screen.getByText("5,000 characters · 12 pages")).toBeTruthy();
    expect(screen.getByText("Little text.").className).toContain("bg-warn-bg");
    expect(document.querySelector("img, b")).toBeNull();
    click(/^Hide preview/);
    expect(screen.queryByRole("region", { name: /^Start of/ })).toBeNull();
    expect(lines()[0]).toContain("Ready");
  });

  it("deletes only after the second click, and can be cancelled", async () => {
    const { state, documents } = store();
    await openPage(documents);
    const deletes = () => state.calls.filter((call) => call.startsWith("DELETE"));
    click("Delete case.pdf");
    expect(screen.getByText(/Answers already shown stay until/).textContent).toContain("Delete case.pdf?");
    expect(document.activeElement?.textContent).toBe("Cancel");
    click("Cancel");
    expect(document.activeElement?.getAttribute("aria-label")).toBe("Delete case.pdf");
    expect(deletes()).toEqual([]);
    click("Delete case.pdf");
    click("Delete case.pdf now");
    expect(await screen.findByText("Nothing is stored yet.")).toBeTruthy();
    expect(document.activeElement?.textContent).toBe("Stored documents");
    expect(deletes()).toEqual(["DELETE /api/documents/id-1"]);
  });

  it("says when a document could not be deleted", async () => {
    await openPage((method) => (method === "DELETE" ? busy() : Response.json([STORED])));
    click("Delete case.pdf");
    click("Delete case.pdf now");
    expect((await screen.findByRole("alert")).textContent).toBe("case.pdf was not deleted. The app is busy. Try again in a moment.");
    expect(storedNames()).toHaveLength(1);
  });

  it("announces each change", async () => {
    await openPage(store((name) => (name === "b.txt" ? unreadable() : undefined)).documents);
    const region = () => within(screen.getByRole("region", { name: "Documents" })).getByRole("status").textContent;
    choose(textFile("a.txt"), textFile("b.exe"));
    expect(region()).toContain("Files chosen: 2. b.exe: Failed: Only");
    click("Add");
    await waitFor(() => expect(region()).toBe("a.txt: Added · 1 chunk"));
  });
});

describe("documents and chat together", () => {
  it("turns document jobs off while an answer is written", async () => {
    const { state, documents } = store();
    const reply = openReply();
    await openPage(documents, [reply.response]);
    choose(textFile("a.txt"));
    fireEvent.change(screen.getByLabelText("Question"), { target: { value: "q" } });
    click("Send");
    expect(screen.getByText("Documents can be changed when the answer is finished.")).toBeTruthy();
    for (const name of ["Add", "Preview of a.txt", "Delete case.pdf"]) {
      expect(isOff(name)).toBe(true);
      click(name);
    }
    expect(state.calls).toEqual(["GET /api/documents"]);
    await act(async () => {
      reply.send(token("x") + done());
      reply.end();
    });
    await waitFor(() => expect(isOff("Add")).toBe(false));
  });

  it("turns Send off while a document is added, keeps the typed text, and reads the status after", async () => {
    let finish: () => void = () => undefined;
    const { documents } = store(() => new Promise((resolve) => (finish = () => resolve(undefined as unknown as Response))));
    const { requests, state } = await openPage(documents, [token("answer") + done()]);
    choose(textFile("a.txt"));
    click("Add");
    expect(await screen.findByText("Adding documents. You can send your question when this is done.")).toBeTruthy();
    const box = screen.getByLabelText("Question") as HTMLTextAreaElement;
    fireEvent.change(box, { target: { value: "q" } });
    expect(isOff("Send")).toBe(true);
    fireEvent.keyDown(box, { key: "Enter" });
    expect(requests).toHaveLength(0);
    expect(box.value).toBe("q");
    state.status = { ...STATUS, chunks: 5 };
    await act(async () => finish());
    expect(await screen.findByText("qwen2.5:7b · 5 chunks")).toBeTruthy();
    click("Send");
    expect(await screen.findByText("answer")).toBeTruthy();
  });

  it("stores nothing in the browser", async () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    await openPage(store().documents);
    choose(textFile("secret.txt"));
    click("Preview of secret.txt");
    await screen.findByRole("region", { name: /^Start of/ });
    click("Add");
    await waitFor(() => expect(lines()[0]).toContain("Added"));
    expect(setItem).not.toHaveBeenCalled();
    expect(localStorage.length + sessionStorage.length).toBe(0);
  });

  it("sends no further file after the page is left", async () => {
    let finish: () => void = () => undefined;
    const { state, documents } = store(() => new Promise((resolve) => (finish = () => resolve(unreadable()))));
    await openPage(documents);
    choose(textFile("a.txt"), textFile("b.txt"));
    click("Add");
    await waitFor(() => expect(state.sent).toHaveLength(1));
    cleanup();
    finish();
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(state.sent).toEqual(["a.txt"]);
  });
});
