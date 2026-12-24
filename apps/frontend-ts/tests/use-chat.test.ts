import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useChat } from "../lib/use-chat";
import { done, fakeServer, openReply, token } from "./fake-server";

const LIMITS = { history_items: 20, history_item_chars: 20_000 };
const start = () => renderHook(() => useChat(LIMITS, { current: "work" })).result;
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 10)));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("useChat", () => {
  it("stop keeps the text, aborts, and leaves room for the next question", async () => {
    const first = openReply();
    const { requests } = fakeServer([first.response, token("new") + done()]);
    const chat = start();
    act(() => chat.current.ask("one", { domain: "default" }));
    first.send(token("kept"));
    await waitFor(() => expect(chat.current.exchanges[0]?.answer).toBe("kept"));

    act(() => chat.current.stop());
    expect(chat.current.exchanges[0]?.state).toBe("stopped");
    expect(chat.current.isAnswering).toBe(false);
    expect(requests[0]?.signal?.aborted).toBe(true);

    act(() => chat.current.ask("two", { domain: "default" }));
    await waitFor(() => expect(chat.current.exchanges[1]?.state).toBe("done"));
    expect(chat.current.exchanges[0]?.answer).toBe("kept");
    expect(requests[1]?.body.history).toEqual([]);
  });

  it("drops an old answer that arrives after New chat, also during the next one", async () => {
    let deliver: (response: Response) => void = () => undefined;
    const late = new Promise<Response>((resolve) => (deliver = resolve));
    const second = openReply();
    fakeServer([late, second.response]);
    const chat = start();
    act(() => chat.current.ask("old", { domain: "default" }));
    act(() => chat.current.clear());
    act(() => chat.current.ask("new", { domain: "default" }));
    second.send(token("right"));
    deliver(new Response(token("wrong") + done()));
    await settle();

    expect(chat.current.exchanges.map(({ question, answer }) => [question, answer])).toEqual([["new", "right"]]);
    expect(chat.current.isAnswering).toBe(true);
  });

  it("ignores a second question while answering, and blank ones", async () => {
    const { requests } = fakeServer([openReply().response]);
    const chat = start();
    act(() => chat.current.ask("  ", { domain: "default" }));
    act(() => {
      chat.current.ask("one", { domain: "default" });
      chat.current.ask("two", { domain: "default" });
    });
    await settle();
    expect(requests.map(({ body }) => body.question)).toEqual(["one"]);
  });

  it("sends the first answer as history, and the settings as given", async () => {
    const { requests } = fakeServer([token("first answer") + done(), done()]);
    const chat = start();
    act(() => chat.current.ask("first question", { domain: "legal" }));
    await waitFor(() => expect(chat.current.isAnswering).toBe(false));
    act(() => chat.current.ask("second question", { domain: "legal" }));
    await waitFor(() => expect(requests).toHaveLength(2));
    expect(requests[1]?.body).toEqual({
      question: "second question",
      history: [{ role: "user", content: "first question" }, { role: "assistant", content: "first answer" }],
      settings: { domain: "legal" },
    });
  });

  it("never sends more messages than the server accepts", async () => {
    const { requests } = fakeServer(Array.from({ length: 12 }, () => token("a") + done()));
    const chat = start();
    for (let turn = 0; turn < 12; turn++) {
      act(() => chat.current.ask(`q${turn}`, { domain: "default" }));
      await waitFor(() => expect(chat.current.exchanges[turn]?.state).toBe("done"));
    }
    expect(requests[11]?.body.history).toHaveLength(20);
    expect(requests[11]?.body.history?.[0]?.content).toBe("q1");
  });

  it("aborts when the page is left", () => {
    const { requests } = fakeServer([openReply().response]);
    const { result, unmount } = renderHook(() => useChat(LIMITS, { current: "work" }));
    act(() => result.current.ask("q", { domain: "default" }));
    unmount();
    expect(requests[0]?.signal?.aborted).toBe(true);
  });
});
