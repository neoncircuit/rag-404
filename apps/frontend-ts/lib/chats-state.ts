import { type ChatAction, chatReducer, type Exchange, type SummaryTarget } from "./chat-state";

/** A conversation. It uses one collection, so texts of different collections never meet. */
export interface Chat {
  id: number;
  /** The first question, until the user changes it. */
  name: string;
  /** Null until the server has named its collection. */
  collection: string | null;
  exchanges: Exchange[];
}

/** All chats, newest first, and the one on the screen. Null is a new chat without a question. */
export interface ChatsState {
  chats: Chat[];
  openId: number | null;
}

/** Changes to the chats. */
export type ChatsAction =
  | { type: "ask"; chatId: number; collection: string | null; id: number; question: string; summaryOf: SummaryTarget | null; types?: string[] | null; replaces?: number | null }
  | { type: "exchange"; action: Exclude<ChatAction, { type: "start" | "clear" }> }
  | { type: "open"; chatId: number | null }
  | { type: "rename"; chatId: number; name: string }
  | { type: "remove"; chatId: number };

/**
 * What stays of a chat when a question is changed, because later answers were based on it.
 *
 * @param exchanges - The conversation.
 * @param replaced - The changed question, or null for one that is added at the end.
 */
export function before(exchanges: Exchange[], replaced: number | null): Exchange[] {
  const at = exchanges.findIndex(({ id }) => id === replaced);
  return at < 0 ? exchanges : exchanges.slice(0, at);
}

/** State of a page that was just opened. */
export const NO_CHATS: ChatsState = { chats: [], openId: null };

/**
 * Whether a chat can go on in the open collection. An unknown name on either side does not count as a difference.
 *
 * @param chat - The chat.
 * @param shown - Collection that is open, if known.
 */
export function fits(chat: Chat, shown: string | null): boolean {
  return chat.collection === null || shown === null || chat.collection === shown;
}

/** Apply one change. The first question creates its chat and opens it. */
export function chatsReducer(state: ChatsState, action: ChatsAction): ChatsState {
  const change = (chatId: number, update: (chat: Chat) => Chat) =>
    ({ ...state, chats: state.chats.map((chat) => (chat.id === chatId ? update(chat) : chat)) });

  switch (action.type) {
    case "ask": {
      const { chatId, collection, id, question, summaryOf, types, replaces = null } = action;
      const start: ChatAction = { type: "start", id, question, summaryOf, types };
      if (!state.chats.some((chat) => chat.id === chatId)) {
        const chat = { id: chatId, name: question.trim(), collection, exchanges: chatReducer([], start) };
        return { chats: [chat, ...state.chats], openId: chatId };
      }
      return change(chatId, (chat) => {
        const [first] = chat.exchanges;
        const isNamedAfterIt = first?.id === replaces && first.question.trim() === chat.name;
        return {
          ...chat,
          name: isNamedAfterIt ? question.trim() : chat.name,
          collection: chat.collection ?? collection,
          exchanges: chatReducer(before(chat.exchanges, replaces), start),
        };
      });
    }
    case "exchange": {
      const owner = state.chats.find(({ exchanges }) => exchanges.some(({ id }) => id === action.action.id));
      return owner ? change(owner.id, (chat) => ({ ...chat, exchanges: chatReducer(chat.exchanges, action.action) })) : state;
    }
    case "open": return { ...state, openId: action.chatId };
    case "rename": return action.name.trim() === "" ? state : change(action.chatId, (chat) => ({ ...chat, name: action.name.trim() }));
    case "remove": return { chats: state.chats.filter(({ id }) => id !== action.chatId), openId: state.openId === action.chatId ? null : state.openId };
  }
}
