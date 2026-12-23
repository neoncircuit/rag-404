"use client";

import { useEffect, useState } from "react";
import { Answer } from "../components/Answer";
import { Disclaimer } from "../components/Disclaimer";
import { Documents } from "../components/Documents";
import { DomainSelect } from "../components/DomainSelect";
import { LookControls } from "../components/LookControls";
import { QuestionBox } from "../components/QuestionBox";
import { StatusLine } from "../components/StatusLine";
import { type ApiSettings, getSettings } from "../lib/api";
import type { ChatDomain } from "../lib/api-types";
import { useChat } from "../lib/use-chat";
import { type DocumentJob, useDocuments } from "../lib/use-documents";
import { useFollow } from "../lib/use-follow";
import { useLook } from "../lib/use-look";
import { useStatus } from "../lib/use-status";

/** Used when the server does not send its settings. Same values as docs/web_api.md. */
const FALLBACK: ApiSettings = {
  domain: { default: "default", options: ["default", "legal", "medical"] },
  limits: { question_chars: 1000, history_items: 20, history_item_chars: 20_000, upload_mb: 50, upload_types: [".pdf", ".txt", ".md", ".docx"] },
};

const WAIT_REASONS: Record<DocumentJob, string> = {
  add: "Adding documents. You can send your question when this is done.",
  preview: "Reading a document. You can send your question when this is done.",
  delete: "Deleting a document. You can send your question when this is done.",
};

/** Chat page. */
export default function Home() {
  const [settings, setSettings] = useState(FALLBACK);
  const [chosen, setChosen] = useState<ChatDomain | null>(null);
  const domain = chosen ?? settings.domain.default;
  const chat = useChat(settings.limits);
  const documents = useDocuments(settings.limits, chat.isAnswering);
  const isWaiting = documents.job !== null;
  const status = useStatus(chat.isAnswering || isWaiting);
  const look = useLook();
  useFollow(chat.exchanges, chat.exchanges.length);

  useEffect(() => {
    const controller = new AbortController();
    void getSettings(controller.signal).then((next) => {
      if (next) setSettings(next);
    });
    return () => controller.abort();
  }, []);

  const ask = (question: string) => {
    if (!isWaiting) chat.ask(question, domain);
  };

  return (
    <>
      <div aria-hidden="true" className="absolute inset-x-0 top-0 h-1 bg-decor" />
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col px-4 pt-1">
        <header className="space-y-3 border-b border-line py-4">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <h1 aria-label="RAG-404" className="text-xl font-semibold">
              RAG<span aria-hidden="true" className="text-decor">{"//"}</span>404
            </h1>
            <span className="rounded-look bg-accent px-2 py-1 text-xs font-medium text-on-accent">
              Offline: your documents stay on this computer
            </span>
            <button
              type="button"
              onClick={chat.clear}
              className="ml-auto rounded-look border border-control bg-surface px-3 py-1.5 text-sm hover:bg-page"
            >
              New chat
            </button>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-sm">
            <DomainSelect value={domain} options={settings.domain.options} onChange={setChosen} />
            <StatusLine status={status} />
          </div>
          <LookControls look={look.look} onSchemeChange={look.setScheme} onModeChange={look.setMode} />
        </header>
        <Documents documents={documents} limits={settings.limits} isAnswering={chat.isAnswering} />
        <section aria-label="Conversation" className="grow space-y-8 py-6">
          {chat.exchanges.map((exchange) => (
            <Answer key={exchange.id} exchange={exchange} canAsk={!chat.isAnswering && !isWaiting} onAskAgain={ask} />
          ))}
        </section>
        <div className="sticky bottom-0 space-y-2 border-t border-line bg-page py-3">
          <Disclaimer domain={domain} />
          <QuestionBox
            limit={settings.limits.question_chars}
            answering={chat.isAnswering}
            blockedReason={documents.job && WAIT_REASONS[documents.job]}
            onAsk={ask}
            onStop={chat.stop}
          />
        </div>
      </main>
    </>
  );
}
