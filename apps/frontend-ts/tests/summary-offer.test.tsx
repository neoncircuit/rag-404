import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { asksForSummary } from "../lib/summary-request";
import { done, fakeServer, STORED, token } from "./fake-server";

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const conversation = () => screen.getByRole("region", { name: "Conversation" }).textContent;
const offer = () => screen.queryByRole("group", { name: "Summary offer" });
const inOffer = (name: string | RegExp) => fireEvent.click(within(offer()!).getByRole("button", { name }));
const box = () => screen.getByLabelText("Question") as HTMLTextAreaElement;
const send = (question: string) => {
  fireEvent.change(box(), { target: { value: question } });
  click("Send");
};
async function openPage(replies: string[], documents: object[] = [STORED]) {
  const server = fakeServer(replies, { documents: () => Response.json(documents) });
  render(<Home />);
  await screen.findByText(/4 chunks/);
  await screen.findByRole("button", { name: `Documents (${documents.length})` });
  return server;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("requests for a whole summary", () => {
  it.each([
    "Summarise the case.", "summarize this", "Give me a summary of the case.", "Can you summarise this document?", "Please provide a brief summary of the judgment",
    "Could you give me an overview of the whole article, please?", "What is this document about?", "What's the case about", "Summary", "summary please", "tl;dr", "Sum up the paper in 5 sentences.",
    "I want a summary of this case", "Write a short summary of the uploaded file for me", "Summarise Pang Koi Fa v Lim Djoe Phing", "Give me a summary of the case Pang Koi Fa v Lim Djoe Phing.", "Summarise case.pdf",
  ])("%s", (question) => expect(asksForSummary(question)).toBe(true));

  it.each([
    "Summarise the three-stage test from Caparo v Dickman.", "Give me a summary of the judge's reasons", "What is the Caparo test about?", "Summarise what the article says about policy.",
    "What did the case say about proximity?", "What negligent act did the defendant commit during the operation on 6 June 1985?", "Who was the plaintiff in Pang Koi Fa v Lim Djoe Phing and what was her relationship to the deceased?",
    "Does the document contain a summary?", "Summarise the test in Anns v Merton", "",
  ])("not: %s", (question) => expect(asksForSummary(question)).toBe(false));
});

describe("offer of a summary", () => {
  it("sends nothing until the summary is started", async () => {
    const { requests } = await openPage([token("whole") + done()]);
    send("Summarise the case.");
    expect(offer()?.textContent).toContain("Summarise the case.");
    expect(document.activeElement?.textContent).toBe("Summarise case.pdf");
    expect(requests).toHaveLength(0);
    inOffer("Summarise case.pdf");
    await waitFor(() => expect(conversation()).toContain("whole"));
    expect(requests[0]?.url).toBe("/api/documents/id-1/summary");
    expect(offer()).toBeNull();
  });

  it("lets the user choose between several documents", async () => {
    const { requests } = await openPage([token("whole") + done()], [STORED, { ...STORED, document_id: "id-2", filename: "other.pdf" }]);
    send("Summarise the case.");
    fireEvent.change(screen.getByLabelText("Document to summarise"), { target: { value: "id-2" } });
    inOffer("Summarise other.pdf");
    await waitFor(() => expect(conversation()).toContain("whole"));
    expect(requests[0]?.url).toBe("/api/documents/id-2/summary");
  });

  it("can be passed over or closed", async () => {
    const { requests } = await openPage([token("five passages") + done()]);
    send("Summarise the case.");
    inOffer("Close");
    expect(offer()).toBeNull();
    expect(document.activeElement).toBe(box());
    expect(requests).toHaveLength(0);
    send("Summarise the case.");
    inOffer("Ask anyway");
    await waitFor(() => expect(conversation()).toContain("five passages"));
    expect(requests[0]?.body.question).toBe("Summarise the case.");
    expect(offer()).toBeNull();
  });

  it("keeps the place of an edited question", async () => {
    const { requests } = await openPage([token("a1") + done(), token("a2") + done()]);
    send("Why?");
    await waitFor(() => expect(conversation()).toContain("a1"));
    await screen.findByRole("button", { name: "Send" });
    click("Edit");
    fireEvent.change(screen.getByLabelText("Edit question"), { target: { value: "Summarise the case." } });
    click("Save and ask");
    expect(conversation()).toContain("a1");
    inOffer("Ask anyway");
    await waitFor(() => expect(conversation()).toContain("a2"));
    expect(conversation()).not.toContain("a1");
    expect(requests.at(-1)?.body.history).toEqual([]);
  });

  it("stays with its chat, and another question replaces it", async () => {
    await openPage([token("a1") + done(), token("a2") + done()]);
    send("Why?");
    await waitFor(() => expect(conversation()).toContain("a1"));
    await screen.findByRole("button", { name: "Send" });
    send("Summarise the case.");
    click("New chat");
    expect(offer()).toBeNull();
    fireEvent.click(within(screen.getByRole("list", { name: "Chats" })).getByRole("button", { name: /^Why/ }));
    expect(offer()).toBeTruthy();
    send("When?");
    await waitFor(() => expect(conversation()).toContain("a2"));
    expect(offer()).toBeNull();
  });

  it("is not made without documents", async () => {
    const { requests } = await openPage([token("none") + done()], []);
    send("Summarise the case.");
    await waitFor(() => expect(conversation()).toContain("none"));
    expect(requests).toHaveLength(1);
  });
});
