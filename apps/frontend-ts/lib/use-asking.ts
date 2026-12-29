import { useState } from "react";
import type { ChatSettings } from "./api-types";
import type { Exchange, SummaryTarget } from "./chat-state";
import { asksForSummary } from "./summary-request";
import type { UseChatsResult } from "./use-chats";

/** A question that waits, because it asks for a summary of a whole document. */
interface Waiting {
  chatId: number | null;
  question: string;
  replaces: number | null;
}

/** What {@link useAsking} needs from the page. */
export interface AskingOptions {
  chat: Pick<UseChatsResult, "ask" | "summarise">;
  /** The chat on the screen, or null for a new one. */
  chatId: number | null;
  canAsk: boolean;
  hasDocuments: boolean;
  settings: ChatSettings;
  /** Called when the element with the keyboard focus goes away. */
  onLeave: () => void;
}

/**
 * Send questions of the open chat. A request for a whole summary waits for a choice, because an answer from a few
 * passages can mix up a case with others that the document only cites.
 */
export function useAsking({ chat, chatId, canAsk, hasDocuments, settings, onLeave }: AskingOptions) {
  const [waiting, setWaiting] = useState<Waiting | null>(null);
  const offered = waiting?.chatId === chatId ? waiting : null;

  const send = (question: string, replaces: number | null) => {
    if (!canAsk) return;
    setWaiting(null);
    chat.ask(question, settings, replaces);
  };
  const ask = (question: string, replaces: number | null = null) => {
    if (canAsk && hasDocuments && asksForSummary(question)) {
      setWaiting({ chatId, question, replaces });
      return;
    }
    send(question, replaces);
    if (replaces !== null) onLeave();
  };

  return {
    /** The question that waits for a choice in this chat, or null. */
    offered: offered?.question ?? null,
    ask: (question: string) => ask(question),
    edit: (id: number, question: string) => ask(question, id),
    askAgain: ({ summaryOf, question }: Exchange) => {
      if (summaryOf === null) send(question, null);
      else if (canAsk) chat.summarise(summaryOf);
    },
    askAnyway: () => {
      if (offered) send(offered.question, offered.replaces);
      onLeave();
    },
    summarise: (target: SummaryTarget) => {
      setWaiting(null);
      chat.summarise(target);
      onLeave();
    },
    close: () => {
      setWaiting(null);
      onLeave();
    },
  };
}
