import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, fakeServer, openReply, STATUS, token } from "./fake-server";

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const list = () => screen.getByRole("list", { name: "Chats" });
const names = () => within(list()).queryAllByRole("listitem").map((item) => item.querySelector("button")?.title);
const openRow = (name: string) => fireEvent.click(within(list()).getByRole("button", { name: new RegExp(`^${name}`) }));
const conversation = () => screen.getByRole("region", { name: "Conversation" }).textContent;
const canSend = () => !screen.getByRole("button", { name: "Send" }).hasAttribute("disabled");
const type = (text: string) => fireEvent.change(screen.getByLabelText("Question"), { target: { value: text } });

async function openPage(...options: Parameters<typeof fakeServer>) {
  const server = fakeServer(...options);
  render(<Home />);
  await screen.findByText(/4 chunks/);
  return server;
}
async function ask(question: string, answer: string) {
  type(question);
  click("Send");
  await waitFor(() => expect(conversation()).toContain(answer));
  await screen.findByRole("button", { name: "Send" });
}
async function openCollection(name: string) {
  click(/^Documents/);
  fireEvent.change(await screen.findByLabelText("Collection"), { target: { value: name } });
  click("Open");
  await screen.findByText(`Collection ${name} is open.`);
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.innerWidth = 1024;
});

describe("chat list", () => {
  it("lists a chat after its first question, and goes back to it", async () => {
    await openPage([token("one") + done(), token("two") + done()]);
    expect(screen.getByText("No chats yet.")).toBeTruthy();
    await ask("first?", "one");
    click("New chat");
    expect(conversation()).toBe("");
    expect(document.activeElement).toBe(screen.getByLabelText("Question"));
    await ask("second?", "two");
    expect(names()).toEqual(["second?", "first?"]);
    openRow("first");
    expect(conversation()).toContain("one");
    expect(conversation()).not.toContain("two");
    expect(within(list()).getByRole("button", { name: /^first/ }).getAttribute("aria-current")).toBe("true");
  });

  it("renames and deletes the open one, after one question", async () => {
    await openPage([token("one") + done()]);
    await ask("first?", "one");
    click("Rename");
    const field = screen.getByLabelText("Name of the chat") as HTMLInputElement;
    expect([field.value, document.activeElement]).toEqual(["first?", field]);
    fireEvent.change(field, { target: { value: "Duty" } });
    fireEvent.submit(field);
    expect(names()).toEqual(["Duty"]);
    expect(document.activeElement?.textContent).toBe("Rename");
    click("Rename");
    fireEvent.change(screen.getByLabelText("Name of the chat"), { target: { value: "Wrong" } });
    fireEvent.keyDown(screen.getByLabelText("Name of the chat"), { key: "Escape" });
    expect(names()).toEqual(["Duty"]);

    click("Delete chat Duty");
    expect(document.activeElement?.textContent).toBe("Cancel");
    click("Delete chat");
    expect(screen.getByText("No chats yet.")).toBeTruthy();
    expect(conversation()).toBe("");
    expect(document.activeElement).toBe(screen.getByLabelText("Question"));
  });

  it("deletes a chat that is not open, and leaves the open one alone", async () => {
    await openPage([token("one") + done(), token("two") + done()]);
    await ask("first?", "one");
    click("New chat");
    await ask("second?", "two");
    click("Delete chat first?");
    click("Cancel");
    expect(names()).toEqual(["second?", "first?"]);
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Delete chat first?" }));
    click("Delete chat first?");
    click("Delete chat");
    expect(names()).toEqual(["second?"]);
    expect(conversation()).toContain("two");
  });

  it("shows where an answer is being written, and lets no other chat ask meanwhile", async () => {
    const reply = openReply();
    const { requests } = await openPage([reply.response]);
    type("slow?");
    click("Send");
    click("New chat");
    type("next?");
    expect(within(list()).getByText("Writing…")).toBeTruthy();
    expect(screen.getByText("Another chat is writing an answer. You can send your question when this is done.")).toBeTruthy();
    expect(canSend()).toBe(false);
    act(() => reply.send(token("late") + done()));
    await waitFor(() => expect(canSend()).toBe(true));
    expect(conversation()).toBe("");
    openRow("slow");
    expect(conversation()).toContain("late");
    expect(requests).toHaveLength(1);
  });

  it("comes back to the chat from the results", async () => {
    await openPage([token("one") + done()]);
    await ask("first?", "one");
    click("Results");
    openRow("first");
    expect(conversation()).toContain("one");
    click("Results");
    click("New chat");
    expect(conversation()).toBe("");
  });

  it("writes nothing about a chat into the browser", async () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    await openPage([token("one") + done()]);
    await ask("secret?", "one");
    click("New chat");
    openRow("secret");
    expect(setItem).not.toHaveBeenCalled();
    setItem.mockRestore();
  });
});

describe("chats and collections", () => {
  it("shows a new chat after another collection was opened, and opens the old one with its chat", async () => {
    const { requests, state } = await openPage([token("one") + done(), token("two") + done(), token("three") + done()]);
    await ask("first?", "one");
    await openCollection("work");
    state.status = { ...STATUS, collection: "work" };
    expect(conversation()).toBe("");
    await ask("second?", "two");
    await screen.findByText(/collection work$/);

    state.status = STATUS;
    openRow("first");
    expect(conversation()).toContain("one");
    type("third?");
    await waitFor(() => expect(canSend()).toBe(true));
    await ask("third?", "three");
    expect(requests.map(({ headers }) => new Headers(headers).get("X-Collection"))).toEqual(["default", "work", "default"]);
    expect(requests.map(({ body }) => body.history?.length)).toEqual([0, 0, 2]);
  });

  it("can be read but not continued when its collection cannot be opened", async () => {
    let isGone = false;
    const library = (method: string) => {
      if (method === "GET") return Response.json({ current: "default", collections: ["default", "work"] });
      return isGone ? Response.json({ error: { code: "not_found", message: "Collection not found." } }, { status: 404 }) : Response.json({ current: "work", collections: ["default", "work"] });
    };
    const { requests } = await openPage([token("one") + done()], { library });
    await ask("first?", "one");
    await openCollection("work");
    isGone = true;
    openRow("first");
    expect((await screen.findByRole("alert")).textContent).toContain("Collection default could not be opened. Collection not found.");
    expect(conversation()).toContain("one");
    type("again?");
    expect(canSend()).toBe(false);
    isGone = false;
    click("New chat");
    expect(canSend()).toBe(true);
    expect(requests).toHaveLength(1);
  });

  it("asks for a click when the server opened another one by itself", async () => {
    const { state } = await openPage([token("one") + done()], { status: { ...STATUS, collection: "work" } });
    state.status = STATUS;
    await ask("first?", "one");
    expect(await screen.findByText("This chat belongs to collection work, which is not open.")).toBeTruthy();
    type("again?");
    expect(canSend()).toBe(false);
    click("Open work");
    await waitFor(() => expect(canSend()).toBe(true));
  });
});

describe("side panel", () => {
  it("shows one part at a time and closes again", async () => {
    await openPage([]);
    const isOpen = (name: RegExp) => screen.getByRole("button", { name }).getAttribute("aria-expanded");
    expect([isOpen(/^Documents/), isOpen(/^Settings/)]).toEqual(["false", "false"]);
    click(/^Settings/);
    expect(screen.getByLabelText("Domain")).toBeTruthy();
    click(/^Documents/);
    expect(screen.queryByLabelText("Domain")).toBeNull();
    expect([isOpen(/^Documents/), isOpen(/^Settings/)]).toEqual(["true", "false"]);
    click(/^Documents/);
    expect(screen.queryByRole("region", { name: "Documents" })).toBeNull();
  });

  it("takes the place of the conversation on a narrow screen, and a summary brings it back", async () => {
    window.innerWidth = 800;
    await openPage([token("short") + done()]);
    click(/^Documents/);
    expect(screen.queryByRole("region", { name: "Conversation" })).toBeNull();
    await waitFor(() => expect(screen.getByRole("button", { name: "Summarise case.pdf" })).toBeTruthy());
    click("Summarise case.pdf");
    await waitFor(() => expect(conversation()).toContain("short"));
    expect(names()).toEqual(["Summary of case.pdf"]);
  });

  it("has a menu button that a choice closes", async () => {
    await openPage([]);
    const menu = () => screen.getByRole("button", { name: "Menu" }).getAttribute("aria-expanded");
    expect(menu()).toBe("false");
    click("Menu");
    expect(menu()).toBe("true");
    click("New chat");
    expect(menu()).toBe("false");
  });
});
