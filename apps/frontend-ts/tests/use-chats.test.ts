import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useChats } from "../lib/use-chats";
import { done, fakeServer, openReply, token } from "./fake-server";

const LIMITS = { history_items: 20, history_item_chars: 20_000 };
const start = (shown: { current: string | null } = { current: "work" }) => renderHook(() => useChats(LIMITS, shown)).result;
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 10)));
const ask = (chats: ReturnType<typeof start>, question: string) => act(() => chats.current.ask(question, { domain: "default" }));
const finished = (chats: ReturnType<typeof start>) => waitFor(() => expect(chats.current.answeringId).toBeNull());

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("one chat", () => {
  it("stop keeps the text, aborts, and leaves room for the next question", async () => {
    const first = openReply();
    const { requests } = fakeServer([first.response, token("new") + done()]);
    const chats = start();
    ask(chats, "one");
    first.send(token("kept"));
    await waitFor(() => expect(chats.current.openChat?.exchanges[0]?.answer).toBe("kept"));

    act(() => chats.current.stop());
    expect(chats.current.openChat?.exchanges[0]?.state).toBe("stopped");
    expect(chats.current.answeringId).toBeNull();
    expect(requests[0]?.signal?.aborted).toBe(true);

    ask(chats, "two");
    await waitFor(() => expect(chats.current.openChat?.exchanges[1]?.state).toBe("done"));
    expect(chats.current.openChat?.exchanges[0]?.answer).toBe("kept");
    expect(requests[1]?.body.history).toEqual([]);
  });

  it("ignores a second question while answering, and blank ones", async () => {
    const { requests } = fakeServer([openReply().response]);
    const chats = start();
    ask(chats, "  ");
    expect(chats.current.chats).toEqual([]);
    act(() => {
      chats.current.ask("one", { domain: "default" });
      chats.current.ask("two", { domain: "default" });
    });
    await settle();
    expect(requests.map(({ body }) => body.question)).toEqual(["one"]);
  });

  it("sends the first answer as history, and the settings as given", async () => {
    const { requests } = fakeServer([token("first answer") + done(), done()]);
    const chats = start();
    act(() => chats.current.ask("first question", { domain: "legal" }));
    await finished(chats);
    act(() => chats.current.ask("second question", { domain: "legal" }));
    await waitFor(() => expect(requests).toHaveLength(2));
    expect(requests[1]?.body).toEqual({
      question: "second question",
      history: [{ role: "user", content: "first question" }, { role: "assistant", content: "first answer" }],
      settings: { domain: "legal" },
    });
    expect(chats.current.chats).toHaveLength(1);
  });

  it("never sends more messages than the server accepts", async () => {
    const { requests } = fakeServer(Array.from({ length: 12 }, () => token("a") + done()));
    const chats = start();
    for (let turn = 0; turn < 12; turn++) {
      ask(chats, `q${turn}`);
      await waitFor(() => expect(chats.current.openChat?.exchanges[turn]?.state).toBe("done"));
    }
    expect(requests[11]?.body.history).toHaveLength(20);
    expect(requests[11]?.body.history?.[0]?.content).toBe("q1");
  });

  it("aborts when the page is left", () => {
    const { requests } = fakeServer([openReply().response]);
    const { result, unmount } = renderHook(() => useChats(LIMITS, { current: "work" }));
    act(() => result.current.ask("q", { domain: "default" }));
    unmount();
    expect(requests[0]?.signal?.aborted).toBe(true);
  });
});

describe("several chats", () => {
  it("starts one with the first question, newest first, named after it", async () => {
    fakeServer([token("a") + done(), token("b") + done()]);
    const chats = start();
    ask(chats, " first? ");
    await finished(chats);
    act(() => chats.current.open(null));
    expect(chats.current.openChat).toBeNull();
    ask(chats, "second?");
    await finished(chats);
    expect(chats.current.chats.map(({ name, collection }) => [name, collection])).toEqual([["second?", "work"], ["first?", "work"]]);
    expect(chats.current.openChat?.name).toBe("second?");
  });

  it("keeps their messages apart", async () => {
    const { requests } = fakeServer([token("a") + done(), token("b") + done(), token("c") + done()]);
    const chats = start();
    ask(chats, "first?");
    await finished(chats);
    const first = chats.current.openChat?.id ?? -1;
    act(() => chats.current.open(null));
    ask(chats, "second?");
    await finished(chats);
    act(() => chats.current.open(first));
    ask(chats, "third?");
    await finished(chats);
    expect(requests.map(({ body }) => body.history?.map(({ content }) => content))).toEqual([[], [], ["first?", "a"]]);
    expect(chats.current.openChat?.exchanges.map(({ answer }) => answer)).toEqual(["a", "c"]);
  });

  it("writes an answer into its own chat while another one is open", async () => {
    const reply = openReply();
    const { requests } = fakeServer([reply.response]);
    const chats = start();
    ask(chats, "slow?");
    const id = chats.current.openChat?.id;
    act(() => chats.current.open(null));
    ask(chats, "too early");
    reply.send(token("late") + done());
    await finished(chats);
    expect(chats.current.openChat).toBeNull();
    expect(chats.current.chats.map(({ exchanges }) => exchanges[0]?.answer)).toEqual(["late"]);
    expect(chats.current.chats[0]?.id).toBe(id);
    expect(requests).toHaveLength(1);
  });

  it("drops the answer of a deleted chat, also when it arrives during the next one", async () => {
    let deliver: (response: Response) => void = () => undefined;
    const late = new Promise<Response>((resolve) => (deliver = resolve));
    const second = openReply();
    const { requests } = fakeServer([late, second.response]);
    const chats = start();
    ask(chats, "old");
    act(() => chats.current.remove(chats.current.openChat?.id ?? -1));
    expect(requests[0]?.signal?.aborted).toBe(true);
    expect([chats.current.openChat, chats.current.answeringId]).toEqual([null, null]);
    ask(chats, "new");
    second.send(token("right"));
    deliver(new Response(token("wrong") + done()));
    await settle();
    expect(chats.current.chats.map(({ name, exchanges }) => [name, exchanges[0]?.answer])).toEqual([["new", "right"]]);
    expect(chats.current.answeringId).toBe(chats.current.openChat?.id);
  });

  it("deletes one without touching the open one or a running answer", async () => {
    const reply = openReply();
    const { requests } = fakeServer([token("a") + done(), reply.response]);
    const chats = start();
    ask(chats, "first?");
    await finished(chats);
    const first = chats.current.openChat?.id ?? -1;
    act(() => chats.current.open(null));
    ask(chats, "second?");
    act(() => chats.current.remove(first));
    expect(chats.current.chats.map(({ name }) => name)).toEqual(["second?"]);
    expect(chats.current.openChat?.name).toBe("second?");
    expect(requests[1]?.signal?.aborted).toBe(false);
  });

  it("renames one, but not to nothing", async () => {
    fakeServer([done()]);
    const chats = start();
    ask(chats, "first?");
    const id = chats.current.openChat?.id ?? -1;
    act(() => chats.current.rename(id, "  Duty of care "));
    expect(chats.current.openChat?.name).toBe("Duty of care");
    act(() => chats.current.rename(id, "   "));
    expect(chats.current.openChat?.name).toBe("Duty of care");
    await finished(chats);
  });

  it("starts another one when a different collection is open, so texts never mix", async () => {
    const shown = { current: "work" };
    const { requests } = fakeServer([token("a") + done(), token("b") + done()]);
    const chats = start(shown);
    ask(chats, "first?");
    await finished(chats);
    shown.current = "private";
    act(() => chats.current.summarise({ document_id: "id-1", filename: "case.pdf" }));
    await finished(chats);
    expect(chats.current.chats.map(({ name, collection }) => [name, collection])).toEqual([["Summary of case.pdf", "private"], ["first?", "work"]]);
    expect(requests.map(({ headers }) => new Headers(headers).get("X-Collection"))).toEqual(["work", "private"]);
  });

  it("belongs to the first collection that becomes known", async () => {
    const shown: { current: string | null } = { current: null };
    fakeServer([token("a") + done(), token("b") + done()]);
    const chats = start(shown);
    ask(chats, "first?");
    await finished(chats);
    expect(chats.current.openChat?.collection).toBeNull();
    shown.current = "work";
    ask(chats, "second?");
    await finished(chats);
    expect(chats.current.chats.map(({ collection }) => collection)).toEqual(["work"]);
  });
});
