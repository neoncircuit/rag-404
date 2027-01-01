import { describe, expect, it } from "vitest";
import { buildHistory, chatReducer, type Exchange } from "../lib/chat-state";

function exchange(id: number, answer: string, state: Exchange["state"] = "done"): Exchange {
  return { id, question: `q${id}`, summaryOf: null, types: null, progress: null, answer, sources: [], state, refusal: null, validation: null, latencyMs: null, usage: null, model: null, error: null };
}

describe("chat state", () => {
  it("starts and accumulates tokens and sources", () => {
    let state = chatReducer([], { type: "start", id: 1, question: "question", summaryOf: null });
    state = chatReducer(state, { type: "sources", id: 1, sources: [], model: null });
    state = chatReducer(state, { type: "token", id: 1, text: "hé" });
    expect(state[0]?.answer).toBe("hé");
  });

  it("keeps only eligible history at both limits", () => {
    const exchanges = [exchange(1, "old", "done"), exchange(2, "kept", "failed"), exchange(3, "new", "done")];
    // The limit counts messages: a third one would be half a pair
    expect(buildHistory(exchanges, { history_items: 3, history_item_chars: 20000 })).toEqual([
      { role: "user", content: "q3" }, { role: "assistant", content: "new" },
    ]);
    expect(buildHistory(exchanges, { history_items: 1, history_item_chars: 20000 })).toEqual([]);
    expect(buildHistory([exchange(1, "a😀bc")], { history_items: 20, history_item_chars: 3 })).toEqual([
      { role: "user", content: "q1" }, { role: "assistant", content: "a😀b" },
    ]);
  });

  it("excludes stopped, failed and empty answers", () => {
    const exchanges = [exchange(1, " ", "done"), exchange(2, "stop", "stopped"), exchange(3, "fail", "failed")];
    expect(buildHistory(exchanges, { history_items: 20, history_item_chars: 20000 })).toEqual([]);
  });

  it("clear drops the conversation", () => {
    expect(chatReducer([exchange(1, "x")], { type: "clear" })).toEqual([]);
  });
});
