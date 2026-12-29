import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { ReadAloud } from "../components/ReadAloud";
import { toSpeech } from "../lib/speech";
import { done, fakeServer, token } from "./fake-server";
import { fakeSpeech, voice } from "./fake-speech";

const button = (name: string) => screen.queryByRole("button", { name });
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("text for speech", () => {
  it("leaves out source marks and formatting, but keeps years", () => {
    expect(toSpeech("**Dismissed** [1], see *Anns* [1977] 2 All ER 492 [2, 5][3].\n\n- First point ([4]).\n### Result")).toEqual([
      "Dismissed, see Anns [1977] 2 All ER 492.", "First point.", "Result",
    ]);
  });

  it("names a document by its number and drops lines that only list sources", () => {
    expect(toSpeech("According to document [2], she died.\n\nSource: [1], [2]\nCitation: [1]\nReferences:\n- [4]")).toEqual(["According to document 2, she died."]);
  });

  it("divides long text between sentences and loses nothing", () => {
    const text = Array.from({ length: 30 }, (_, at) => `Sentence number ${at} is here.`).join(" ");
    const parts = toSpeech(text);
    expect(parts.length).toBeGreaterThan(1);
    expect(Math.max(...parts.map(({ length }) => length))).toBeLessThanOrEqual(200);
    expect(parts.join(" ")).toBe(text);
  });
});

describe("reading aloud", () => {
  it("is not offered without a local English voice", () => {
    render(<ReadAloud text="Yes." />); // A browser without speech
    expect(button("Read aloud")).toBeNull();
    cleanup();
    fakeSpeech([voice("Online", "en-US", false, true), voice("Huihui", "zh-CN")]);
    render(<ReadAloud text="Yes." />);
    expect(button("Read aloud")).toBeNull();
  });

  it("uses the local voice, also when the list arrives late", () => {
    const speech = fakeSpeech([]);
    render(<ReadAloud text="Yes." />);
    act(() => speech.load([voice("Online", "en-GB", false, true), voice("Mark"), voice("Zira", "en-US", true, true)]));
    click("Read aloud");
    expect(speech.state.spoken.map((part) => [part.text, part.voice?.name, part.lang])).toEqual([["Yes.", "Zira", "en-US"]]);
    expect(button("Stop reading")).toBeTruthy();
    act(() => speech.finish());
    expect(button("Read aloud")).toBeTruthy();
  });

  it("stops at once, and can start again", () => {
    const speech = fakeSpeech([voice("Mark")]);
    render(<ReadAloud text={"One.\nTwo."} />);
    click("Read aloud");
    click("Stop reading");
    expect(speech.state.queue).toEqual([]);
    click("Read aloud");
    expect(speech.said()).toEqual(["One.", "Two.", "One.", "Two."]);
    expect(button("Stop reading")).toBeTruthy();
  });

  it("reads one answer at a time", () => {
    const speech = fakeSpeech([voice("Mark")]);
    render(<><ReadAloud text="First." /><ReadAloud text="Second." /></>);
    fireEvent.click(screen.getAllByRole("button")[0]!);
    fireEvent.click(screen.getAllByRole("button")[1]!);
    expect(speech.state.queue.map(({ text }) => text)).toEqual(["Second."]);
    expect(screen.getAllByRole("button").map(({ textContent }) => textContent)).toEqual(["Read aloud", "Stop reading"]);
  });

  it("ends when it goes away or the page is left", () => {
    const speech = fakeSpeech([voice("Mark")]);
    const { unmount } = render(<ReadAloud text="One." />);
    click("Read aloud");
    fireEvent(window, new Event("pagehide"));
    expect(speech.state.queue).toEqual([]);
    click("Read aloud");
    unmount();
    expect(speech.state.queue).toEqual([]);
  });

  it("leaves the speech of another answer alone when it goes away", () => {
    const speech = fakeSpeech([voice("Mark")]);
    const { rerender } = render(<><ReadAloud key="a" text="One." /><ReadAloud key="b" text="Two." /></>);
    fireEvent.click(screen.getAllByRole("button")[0]!);
    rerender(<><ReadAloud key="a" text="One." /></>);
    expect(speech.state.queue.map(({ text }) => text)).toEqual(["One."]);
  });
});

describe("in a chat", () => {
  async function answer(reply: string) {
    const speech = fakeSpeech([voice("Mark")]);
    fakeServer([reply]);
    render(<Home />);
    await screen.findByText(/4 chunks/);
    expect(button("Read aloud")).toBeNull();
    fireEvent.change(screen.getByLabelText("Question"), { target: { value: "Why?" } });
    click("Send");
    await waitFor(() => expect(button("Read aloud")).toBeTruthy());
    return speech;
  }

  it("ends when another view or a new chat is opened", async () => {
    const speech = await answer(token("Because. [1]") + done());
    click("Read aloud");
    expect(speech.said()).toEqual(["Because."]);
    click("Results");
    expect(speech.state.queue).toEqual([]);
    click("Chat");
    click("Read aloud");
    click("New chat");
    expect(speech.state.queue).toEqual([]);
  });

  it("speaks the safety warning first", async () => {
    const speech = await answer(token("Because.") + done({ passed: false, warnings: ["x"] }));
    click("Read aloud");
    expect(speech.said()).toEqual(["Safety warning. Check this answer against the sources.", "Because."]);
  });
});
