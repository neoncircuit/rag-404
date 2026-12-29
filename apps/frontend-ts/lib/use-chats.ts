import { useCallback, useEffect, useReducer, useRef } from "react";
import type { ChatEvent, ChatSettings } from "./api-types";
import { buildHistory, type ExchangeLimits, type SummaryTarget } from "./chat-state";
import { streamChat, streamSummary } from "./chat-stream";
import { before, type Chat, chatsReducer, fits, NO_CHATS } from "./chats-state";
import type { ShownCollection } from "./request";

/** Values and actions exposed to the page. */
export interface UseChatsResult {
  /** Newest first. A chat is listed from its first question on. */
  chats: Chat[];
  /** The chat on the screen, or null for a new one. */
  openChat: Chat | null;
  /** The chat that an answer is being written for. */
  answeringId: number | null;
  /** Ask in the open chat, at the end or in place of an earlier question and all that came after it. */
  ask: (question: string, settings: ChatSettings, replaces?: number | null) => void;
  summarise: (target: SummaryTarget) => void;
  stop: () => void;
  open: (chatId: number | null) => void;
  rename: (chatId: number, name: string) => void;
  /** Delete a chat, and stop its answer if one is being written. */
  remove: (chatId: number) => void;
}

/**
 * Keep several chats in memory and write one answer at a time, whichever chat is on the screen.
 *
 * @param limits - Server limits on the history sent with a question.
 * @param shown - Collection that the questions and summaries are meant for.
 * @returns The chats and their actions. Nothing from a stopped answer is added later.
 */
export function useChats(limits: ExchangeLimits, shown: ShownCollection): UseChatsResult {
  const [{ chats, openId }, dispatch] = useReducer(chatsReducer, NO_CHATS);
  const running = useRef<{ id: number; controller: AbortController } | null>(null);
  const lastId = useRef(0);
  const openChat = chats.find(({ id }) => id === openId) ?? null;
  const answeringId = chats.find(({ exchanges }) => exchanges.some(({ state }) => state === "streaming"))?.id ?? null;

  const stop = useCallback(() => {
    if (!running.current) return;
    const { id, controller } = running.current;
    running.current = null;
    controller.abort();
    dispatch({ type: "exchange", action: { type: "stop", id } });
  }, []);

  const run = (question: string, summaryOf: SummaryTarget | null, types: string[] | null, stream: (signal: AbortSignal, chat: Chat | null) => AsyncGenerator<ChatEvent>, replaces: number | null = null) => {
    if (running.current) return;
    // Another collection was opened since: its texts belong in a chat of their own
    const chat = openChat && fits(openChat, shown.current) ? openChat : null;
    const id = ++lastId.current;
    const controller = new AbortController();
    const { signal } = controller;
    running.current = { id, controller };
    dispatch({ type: "ask", chatId: chat?.id ?? ++lastId.current, collection: shown.current, id, question, summaryOf, types, replaces });

    void (async () => {
      for await (const event of stream(signal, chat)) {
        if (signal.aborted) return;
        if (event.type === "done" || event.type === "error") running.current = null;
        const action = event.type === "error" ? { type: event.type, error: { code: event.code, message: event.message } } : event;
        dispatch({ type: "exchange", action: { ...action, id } });
      }
    })();
  };

  const ask = (question: string, settings: ChatSettings, replaces: number | null = null) => {
    if (question.trim() === "") return;
    const types = settings.document_types ?? null;
    run(question, null, types, (signal, chat) =>
      streamChat({ question, history: buildHistory(before(chat?.exchanges ?? [], replaces), limits, types), settings }, { signal, collection: shown.current }), replaces);
  };

  const summarise = (target: SummaryTarget) =>
    run(`Summary of ${target.filename}`, target, null, (signal) => streamSummary(target.document_id, { signal, collection: shown.current }));

  useEffect(() => stop, [stop]); // Leaving the page

  return {
    chats, openChat, answeringId, ask, summarise, stop,
    open: (chatId) => dispatch({ type: "open", chatId }),
    rename: (chatId, name) => dispatch({ type: "rename", chatId, name }),
    remove: (chatId) => {
      if (chatId === answeringId) stop();
      dispatch({ type: "remove", chatId });
    },
  };
}
