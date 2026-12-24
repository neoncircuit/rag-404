import { useCallback, useEffect, useReducer, useRef } from "react";
import type { ChatEvent, ChatSettings } from "./api-types";
import { buildHistory, chatReducer, type Exchange, type ExchangeLimits, type SummaryTarget } from "./chat-state";
import { streamChat, streamSummary } from "./chat-stream";
import type { ShownCollection } from "./request";

/** Values and actions exposed to the chat page. */
export interface UseChatResult {
  exchanges: Exchange[];
  isAnswering: boolean;
  ask: (question: string, settings: ChatSettings) => void;
  summarise: (target: SummaryTarget) => void;
  stop: () => void;
  clear: () => void;
  /** Keep the conversation on the screen, but never send it again. */
  forget: () => void;
}

/**
 * Run one answer at a time and keep the conversation in memory.
 *
 * @param limits - Server limits on the history sent with a question.
 * @param shown - Collection that the questions and summaries are meant for.
 * @returns The conversation and its actions. Nothing from a stopped or cleared answer is added later.
 */
export function useChat(limits: ExchangeLimits, shown: ShownCollection): UseChatResult {
  const [exchanges, dispatch] = useReducer(chatReducer, []);
  const running = useRef<{ id: number; controller: AbortController } | null>(null);
  const lastId = useRef(0);
  const forgotten = useRef(0);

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

  const run = (question: string, summaryOf: SummaryTarget | null, open: (signal: AbortSignal) => AsyncGenerator<ChatEvent>) => {
    if (running.current) return;
    const id = ++lastId.current;
    const controller = new AbortController();
    const { signal } = controller;
    running.current = { id, controller };
    dispatch({ type: "start", id, question, summaryOf });

    void (async () => {
      for await (const event of open(signal)) {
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

  const ask = (question: string, settings: ChatSettings) => {
    if (question.trim() === "") return;
    run(question, null, (signal) => {
      const known = exchanges.filter(({ id }) => id > forgotten.current);
      return streamChat({ question, history: buildHistory(known, limits), settings }, { signal, collection: shown.current });
    });
  };

  const summarise = (target: SummaryTarget) =>
    run(`Summary of ${target.filename}`, target, (signal) => streamSummary(target.document_id, { signal, collection: shown.current }));

  const forget = useCallback(() => {
    forgotten.current = lastId.current;
  }, []);

  useEffect(() => stop, [stop]); // Leaving the page

  const isAnswering = exchanges.some((exchange) => exchange.state === "streaming");
  return { exchanges, isAnswering, ask, summarise, stop, clear, forget };
}
