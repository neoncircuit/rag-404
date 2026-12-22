import { useCallback, useEffect, useReducer, useRef } from "react";
import type { ChatDomain } from "./api-types";
import { buildHistory, chatReducer, type Exchange, type ExchangeLimits } from "./chat-state";
import { streamChat } from "./chat-stream";

/** Values and actions exposed to the chat page. */
export interface UseChatResult {
  exchanges: Exchange[];
  isAnswering: boolean;
  ask: (question: string, domain: ChatDomain) => void;
  stop: () => void;
  clear: () => void;
}

/**
 * Run one answer at a time and keep the conversation in memory.
 *
 * @param limits - Server limits on the history sent with a question.
 * @returns The conversation and its actions. Nothing from a stopped or cleared answer is added later.
 */
export function useChat(limits: ExchangeLimits): UseChatResult {
  const [exchanges, dispatch] = useReducer(chatReducer, []);
  const running = useRef<{ id: number; controller: AbortController } | null>(null);
  const lastId = useRef(0);

  const stop = useCallback(() => {
    if (!running.current) return;
    const { id, controller } = running.current;
    running.current = null;
    controller.abort();
    dispatch({ type: "stop", id });
  }, []);

  const clear = useCallback(() => {
    stop();
    dispatch({ type: "clear" });
  }, [stop]);

  const ask = (question: string, domain: ChatDomain) => {
    if (running.current || question.trim() === "") return;
    const id = ++lastId.current;
    const controller = new AbortController();
    const { signal } = controller;
    running.current = { id, controller };
    const request = { question, history: buildHistory(exchanges, limits), settings: { domain } };
    dispatch({ type: "start", id, question });

    void (async () => {
      for await (const event of streamChat(request, { signal })) {
        if (signal.aborted) return;
        if (event.type === "done" || event.type === "error") running.current = null;
        if (event.type === "error") {
          dispatch({ type: "error", id, error: { code: event.code, message: event.message } });
        } else {
          dispatch({ ...event, id });
        }
      }
    })();
  };

  useEffect(() => stop, [stop]); // Leaving the page

  const isAnswering = exchanges.some((exchange) => exchange.state === "streaming");
  return { exchanges, isAnswering, ask, stop, clear };
}
