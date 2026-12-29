import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { done, fakeServer, openReply, token } from "./fake-server";

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const conversation = () => screen.getByRole("region", { name: "Conversation" }).textContent;
const names = () => within(screen.getByRole("list", { name: "Chats" })).queryAllByRole("listitem").map((item) => item.querySelector("button")?.title);
const field = () => screen.getByLabelText("Edit question") as HTMLTextAreaElement;
const box = () => screen.getByLabelText("Question") as HTMLTextAreaElement;
const change = (text: string) => fireEvent.change(field(), { target: { value: text } });
const edit = (place: number) => fireEvent.click(screen.getAllByRole("button", { name: "Edit" })[place]!);

async function ask(question: string, answer: string) {
  fireEvent.change(box(), { target: { value: question } });
  click("Send");
  await waitFor(() => expect(conversation()).toContain(answer));
  await screen.findByRole("button", { name: "Send" });
}
/** A page with a chat of questions "q1", "q2"… and answers "a1", "a2"… */
async function openChat(count: number, ...more: Response[] | string[]) {
  const server = fakeServer([...Array.from({ length: count }, (_, at) => token(`a${at + 1}`) + done()), ...more]);
  render(<Home />);
  await screen.findByText(/4 chunks/);
  for (let number = 1; number <= count; number++) await ask(`q${number}`, `a${number}`);
  return server;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("editing a question", () => {
  it("replaces it with everything after it, and sends only what came before", async () => {
    const { requests } = await openChat(3, token("new") + done());
    fireEvent.change(box(), { target: { value: "half typed" } });
    edit(1);
    expect([field().value, document.activeElement]).toEqual(["q2", field()]);
    expect(screen.getByText("The old answer and the question after it will be removed.")).toBeTruthy();
    change("better");
    click("Save and ask");
    await waitFor(() => expect(conversation()).toContain("new"));
    expect(conversation()).toContain("a1");
    expect(conversation()).not.toMatch(/q2|a2|q3|a3/);
    expect(requests.at(-1)?.body.question).toBe("better");
    expect(requests.at(-1)?.body.history?.map(({ content }) => content)).toEqual(["q1", "a1"]);
    expect([box().value, document.activeElement]).toEqual(["half typed", box()]);
    expect(names()).toEqual(["q1"]);
  });

  it("changes nothing on Cancel or Escape", async () => {
    const { requests } = await openChat(2);
    edit(0);
    change("other");
    click("Cancel");
    expect(document.activeElement).toBe(screen.getAllByRole("button", { name: "Edit" })[0]);
    edit(0);
    expect(field().value).toBe("q1");
    fireEvent.keyDown(field(), { key: "Escape" });
    expect(conversation()).toMatch(/q1.*a1.*q2.*a2/);
    expect(requests).toHaveLength(2);
  });

  it("renames a chat that has the name of its first question", async () => {
    await openChat(1, token("new") + done());
    edit(0);
    expect(screen.getByText("The old answer will be removed.")).toBeTruthy();
    change("better");
    fireEvent.keyDown(field(), { key: "Enter" });
    await waitFor(() => expect(conversation()).toContain("new"));
    expect(names()).toEqual(["better"]);
  });

  it("keeps a name that the user gave", async () => {
    await openChat(1, token("new") + done());
    click("Rename");
    fireEvent.change(screen.getByLabelText("Name of the chat"), { target: { value: "Duty" } });
    fireEvent.submit(screen.getByLabelText("Name of the chat"));
    edit(0);
    change("better");
    click("Save and ask");
    await waitFor(() => expect(conversation()).toContain("new"));
    expect(names()).toEqual(["Duty"]);
  });

  it("sends nothing empty, too long or in the middle of a line or a composed word", async () => {
    const { requests } = await openChat(1);
    edit(0);
    for (const text of ["  ", "x".repeat(1001)]) {
      change(text);
      fireEvent.keyDown(field(), { key: "Enter" });
      click("Save and ask");
    }
    expect(screen.getByText("Too long: 1001 of 1000 characters")).toBeTruthy();
    change("fine");
    fireEvent.keyDown(field(), { key: "Enter", shiftKey: true });
    fireEvent.keyDown(field(), { key: "Enter", isComposing: true });
    expect(requests).toHaveLength(1);
  });

  it("waits while an answer is written", async () => {
    const reply = openReply();
    const { requests } = await openChat(1, reply.response);
    edit(0);
    change("better");
    fireEvent.change(box(), { target: { value: "slow?" } });
    click("Send");
    click("Save and ask");
    expect(requests).toHaveLength(2);
    expect(conversation()).toContain("a1");
    act(() => reply.send(token("late") + done()));
    await waitFor(() => expect(screen.getByRole("button", { name: "Save and ask" }).getAttribute("aria-disabled")).toBe("false"));
    expect(field().value).toBe("better");
  });

  it("is not offered for a summary", async () => {
    const server = fakeServer([token("short") + done()]);
    render(<Home />);
    await screen.findByText(/4 chunks/);
    click(/^Documents/);
    fireEvent.click(await screen.findByRole("button", { name: "Summarise case.pdf" }));
    await waitFor(() => expect(conversation()).toContain("short"));
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
    expect(server.requests).toHaveLength(1);
  });
});
