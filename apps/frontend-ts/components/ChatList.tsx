import { useRef } from "react";
import type { Chat } from "../lib/chats-state";
import { useConfirm } from "../lib/use-confirm";
import { ActionButton } from "./ActionButton";
import { RenameChat } from "./RenameChat";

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

/** Properties of {@link Row}. */
interface RowProps {
  chat: Chat;
  isOpen: boolean;
  isWriting: boolean;
  onOpen: () => void;
  onRename: (name: string) => void;
  onDelete: () => void;
}

function Row({ chat, isOpen, isWriting, onOpen, onRename, onDelete }: RowProps) {
  const { isAsking, setIsAsking, openButton, cancelButton } = useConfirm();
  return (
    <li className={`border-l-3 ${isOpen ? "border-accent bg-page" : "border-transparent"}`}>
      <div className="flex items-start">
        <button
          type="button"
          title={chat.name}
          aria-current={isOpen ? "true" : undefined}
          onClick={onOpen}
          className="block min-w-0 grow px-2 py-1.5 text-left hover:bg-page"
        >
          <span className="block truncate">{chat.name}</span>
          <span className="block truncate text-xs text-muted">
            {isWriting ? <span className="text-accent">Writing…</span> : chat.collection}
          </span>
        </button>
        {!isAsking && (
          <button
            ref={openButton}
            type="button"
            title="Delete chat"
            aria-label={`Delete chat ${chat.name}`}
            onClick={() => setIsAsking(true)}
            className="shrink-0 rounded-look px-2.5 py-1.5 text-muted hover:bg-page hover:text-text"
          >
            <span aria-hidden="true">✕</span>
          </button>
        )}
      </div>
      {isAsking && (
        <div role="group" aria-label="Delete chat" className="space-y-2 px-2 pb-2">
          <p>Delete this chat? It cannot be brought back.</p>
          <div className="flex gap-2">
            <ActionButton look="main" onClick={onDelete}>Delete chat</ActionButton>
            <ActionButton ref={cancelButton} onClick={() => setIsAsking(false)}>Cancel</ActionButton>
          </div>
        </div>
      )}
      {isOpen && !isAsking && <div className="px-2 pb-2"><RenameChat name={chat.name} onRename={onRename} /></div>}
    </li>
  );
}

/** The chats of this page, newest first. Each can be deleted, and the open one renamed. */
export function ChatList({ chats, openId, answeringId, onOpen, onRename, onDelete }: ChatListProps) {
  const list = useRef<HTMLUListElement>(null);
  return (
    <>
      <ul ref={list} tabIndex={-1} aria-label="Chats" className="space-y-1 outline-none">
        {chats.map((chat) => (
          <Row
            key={chat.id}
            chat={chat}
            isOpen={chat.id === openId}
            isWriting={chat.id === answeringId}
            onOpen={() => onOpen(chat)}
            onRename={(name) => onRename(chat.id, name)}
            onDelete={() => {
              list.current?.focus(); // The pressed button goes away
              onDelete(chat.id);
            }}
          />
        ))}
      </ul>
      {chats.length === 0 && <p className="text-muted">No chats yet.</p>}
      <p className="mt-2 text-xs text-muted">Chats are not saved. They are gone when you close or reload the page.</p>
    </>
  );
}
