import type { Chat } from "../lib/chats-state";
import { ChatActions } from "./ChatActions";

/** Properties of {@link ChatList}. */
export interface ChatListProps {
  chats: Chat[];
  /** The chat on the screen, or null for a new one or another view. */
  openId: number | null;
  answeringId: number | null;
  onOpen: (chat: Chat) => void;
  onRename: (chatId: number, name: string) => void;
  onDelete: (chatId: number) => void;
}

/** The chats of this page, newest first. The open one can be renamed and deleted. */
export function ChatList({ chats, openId, answeringId, onOpen, onRename, onDelete }: ChatListProps) {
  return (
    <>
      <ul aria-label="Chats" className="space-y-1">
        {chats.map((chat) => {
          const isOpen = chat.id === openId;
          return (
            <li key={chat.id} className={`border-l-3 ${isOpen ? "border-accent bg-page" : "border-transparent"}`}>
              <button
                type="button"
                title={chat.name}
                aria-current={isOpen ? "true" : undefined}
                onClick={() => onOpen(chat)}
                className="block w-full px-2 py-1.5 text-left hover:bg-page"
              >
                <span className="block truncate">{chat.name}</span>
                <span className="block truncate text-xs text-muted">
                  {chat.id === answeringId ? <span className="text-accent">Writing…</span> : chat.collection}
                </span>
              </button>
              {isOpen && (
                <div className="px-2 pb-2">
                  <ChatActions name={chat.name} onRename={(name) => onRename(chat.id, name)} onDelete={() => onDelete(chat.id)} />
                </div>
              )}
            </li>
          );
        })}
      </ul>
      {chats.length === 0 && <p className="text-muted">No chats yet.</p>}
      <p className="mt-2 text-xs text-muted">Chats are not saved. They are gone when you close or reload the page.</p>
    </>
  );
}
