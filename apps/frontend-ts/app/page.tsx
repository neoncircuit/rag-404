"use client";

import { useEffect, useRef, useState } from "react";
import { Answer } from "../components/Answer";
import { Disclaimer } from "../components/Disclaimer";
import { Documents } from "../components/Documents";
import { DomainSelect } from "../components/DomainSelect";
import { LookControls } from "../components/LookControls";
import { QuestionBox } from "../components/QuestionBox";
import { Results } from "../components/Results";
import { type ChangedSettings, Settings } from "../components/Settings";
import { StatusLine } from "../components/StatusLine";
import { type ApiSettings, getSettings } from "../lib/api";
import type { ChatDomain } from "../lib/api-types";
import type { Exchange } from "../lib/chat-state";
import { useChat } from "../lib/use-chat";
import { useDocuments } from "../lib/use-documents";
import { useFollow } from "../lib/use-follow";
import { type Job, useJob } from "../lib/use-job";
import { useLook } from "../lib/use-look";
import { useStatus } from "../lib/use-status";

/** Used when the server does not send its settings. Same values as docs/web_api.md. */
const FALLBACK: ApiSettings = {
  domain: { default: "default", options: ["default", "legal", "medical"] },
  ranges: {
    temperature: { default: 0.2, min: 0, max: 1.5 },
    max_tokens: { default: 512, min: 64, max: 2048 },
    n_results: { default: 5, min: 1, max: 5 },
    min_confidence: { default: 0.3, min: 0, max: 1 },
  },
  limits: { question_chars: 1000, history_items: 20, history_item_chars: 20_000, upload_mb: 50, upload_types: [".pdf", ".txt", ".md", ".docx"] },
};

const WAIT_REASONS: Record<Job, string> = {
  add: "Adding documents. You can send your question when this is done.",
  preview: "Reading a document. You can send your question when this is done.",
  delete: "Deleting. You can send your question when this is done.",
  collection: "Changing the collection. You can send your question when this is done.",
  model: "Changing the model. You can send your question when this is done.",
};

type View = "chat" | "results";
const VIEWS: [View, string][] = [["chat", "Chat"], ["results", "Results"]];

/** The page: the chat with its documents, and the evaluation results. */
export default function Home() {
  const [settings, setSettings] = useState(FALLBACK);
  const [view, setView] = useState<View>("chat");
  const isChat = view === "chat";
  const [chosen, setChosen] = useState<ChatDomain | null>(null);
  const domain = chosen ?? settings.domain.default;
  // The collection on the screen. Sent along, because the server may have opened another one
  const known = useRef<string | null>(null);
  const chat = useChat(settings.limits, known);
  const [changed, setChanged] = useState<ChangedSettings>({});
  const jobs = useJob(chat.isAnswering);
  const documents = useDocuments(settings.limits, jobs, known);
  const isWaiting = jobs.job !== null;
  const status = useStatus(chat.isAnswering || isWaiting);
  const look = useLook();
  useFollow(chat.exchanges, chat.exchanges.length, isChat);

  useEffect(() => {
    const controller = new AbortController();
    void getSettings(controller.signal).then((next) => {
      if (next) setSettings(next);
    });
    return () => controller.abort();
  }, []);

  // The server may open another collection by itself, for example "default" after a restart
  const collection = status?.collection ?? null;
  const { reload } = documents;
  const { forget } = chat;
  useEffect(() => {
    if (collection === null) return;
    const hasChanged = known.current !== null && known.current !== collection;
    known.current = collection;
    if (!hasChanged) return;
    forget();
    const start = async () => {
      await reload();
    };
    void start();
  }, [collection, forget, reload]);

  const ask = (question: string) => {
    if (!isWaiting) chat.ask(question, { domain, ...changed });
  };
  const askAgain = ({ summaryOf, question }: Exchange) => {
    if (summaryOf === null) ask(question);
    else if (!isWaiting) chat.summarise(summaryOf);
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
            <nav aria-label="Views" className="ml-auto flex">
              {VIEWS.map(([name, label]) => (
                <button
                  key={name}
                  type="button"
                  aria-current={view === name ? "page" : undefined}
                  onClick={() => setView(name)}
                  className="border border-control bg-surface px-3 py-1.5 text-sm first:rounded-l-look last:rounded-r-look not-first:border-l-0 hover:bg-page aria-[current]:bg-accent aria-[current]:text-on-accent"
                >
                  {label}
                </button>
              ))}
            </nav>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-sm">
            {isChat && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <DomainSelect value={domain} options={settings.domain.options} onChange={setChosen} />
                <button
                  type="button"
                  onClick={chat.clear}
                  className="rounded-look border border-control bg-surface px-3 py-1.5 hover:bg-page"
                >
                  New chat
                </button>
              </div>
            )}
            <StatusLine status={status} />
          </div>
          <LookControls look={look.look} onSchemeChange={look.setScheme} onModeChange={look.setMode} />
        </header>
        {/* Only hidden, so the conversation, a running answer and chosen files stay */}
        <div hidden={!isChat} className="flex grow flex-col">
          <Documents
            documents={documents}
            limits={settings.limits}
            isAnswering={chat.isAnswering}
            jobs={jobs}
            collection={collection}
            onCollectionOpened={async (name) => {
              known.current = name;
              chat.forget();
              await documents.reload();
            }}
            onSummarise={chat.summarise}
          />
          <Settings ranges={settings.ranges} changed={changed} status={status} jobs={jobs} onChange={setChanged} />
          <section aria-label="Conversation" className="grow space-y-8 py-6">
            {chat.exchanges.map((exchange) => (
              <Answer key={exchange.id} exchange={exchange} canAsk={!jobs.isBlocked} onAskAgain={askAgain} />
            ))}
          </section>
          <div className="sticky bottom-0 space-y-2 border-t border-line bg-page py-3">
            <Disclaimer domain={domain} />
            <QuestionBox
              limit={settings.limits.question_chars}
              answering={chat.isAnswering}
              blockedReason={jobs.job && WAIT_REASONS[jobs.job]}
              onAsk={ask}
              onStop={chat.stop}
            />
          </div>
        </div>
        {!isChat && <Results />}
      </main>
    </>
  );
}
