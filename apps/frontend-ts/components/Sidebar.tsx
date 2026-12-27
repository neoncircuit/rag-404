import type { ReactNode } from "react";
import type { ApiStatus } from "../lib/api";
import { StatusLine } from "./StatusLine";

/** What the page can show. */
export type View = "chat" | "compare" | "results";

const VIEWS: [View, string][] = [["chat", "Chat"], ["compare", "Compare"], ["results", "Results"]];

/** Properties of {@link Sidebar}. */
export interface SidebarProps {
  view: View;
  canCompare: boolean;
  status: ApiStatus | null | undefined;
  /** Whether the menu is open on a narrow screen. A wide one always shows it. */
  isMenuOpen: boolean;
  onMenuChange: (isOpen: boolean) => void;
  onViewChange: (view: View) => void;
  onNewChat: () => void;
  /** The list of chats. */
  children: ReactNode;
}

/** Name of the app, chats, views and the state of the server. */
export function Sidebar({ view, canCompare, status, isMenuOpen, onMenuChange, onViewChange, onNewChat, children }: SidebarProps) {
  return (
    <header className="sticky top-0 z-10 flex max-h-dvh shrink-0 flex-col overflow-y-auto border-line bg-surface text-sm max-md:border-b md:h-dvh md:w-64 md:border-r">
      <div aria-hidden="true" className="h-1 shrink-0 bg-decor" />
      <div className="flex items-center justify-between px-3 py-2">
        <h1 aria-label="RAG-404" className="text-xl font-semibold">
          RAG<span aria-hidden="true" className="text-decor">{"//"}</span>404
        </h1>
        <button
          type="button"
          aria-expanded={isMenuOpen}
          aria-controls="menu"
          onClick={() => onMenuChange(!isMenuOpen)}
          className="rounded-look border border-control px-3 py-1.5 hover:bg-page md:hidden"
        >
          Menu
        </button>
      </div>
      <div id="menu" className={`flex grow flex-col gap-4 px-3 pb-3 ${isMenuOpen ? "" : "max-md:hidden"}`}>
        <button type="button" onClick={onNewChat} className="rounded-look bg-accent px-3 py-2 text-left font-medium text-on-accent hover:opacity-90">
          <span aria-hidden="true">+ </span>New chat
        </button>
        <section aria-label="Your chats" className="grow">{children}</section>
        <nav aria-label="Views">
          {VIEWS.filter(([name]) => name !== "compare" || canCompare).map(([name, label]) => (
            <button
              key={name}
              type="button"
              aria-current={view === name ? "page" : undefined}
              onClick={() => onViewChange(name)}
              className="block w-full border-l-3 border-transparent px-2 py-1.5 text-left hover:bg-page aria-[current]:border-accent aria-[current]:bg-page aria-[current]:font-medium"
            >
              {label}
            </button>
          ))}
        </nav>
        <div className="space-y-2 border-t border-line pt-3 text-xs">
          <p className="text-accent">Offline: your documents stay on this computer</p>
          <StatusLine status={status} />
        </div>
      </div>
    </header>
  );
}
