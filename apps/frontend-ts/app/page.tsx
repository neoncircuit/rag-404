"use client";

import { useEffect, useRef, useState } from "react";
import { Answer } from "../components/Answer";
import { Compare } from "../components/Compare";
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
import { useCompare } from "../lib/use-compare";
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

const COMPARING = "Comparing two answers. You can send your question when this is done.";
const CHATTING = "The chat is writing an answer. You can send your question when this is done.";

type View = "chat" | "compare" | "results";
const VIEWS: [View, string][] = [["chat", "Chat"], ["compare", "Compare"], ["results", "Results"]];

/** The page: the chat with its documents, a comparison of the two setups, and the evaluation results. */
export default function Home() {
  const [settings, setSettings] = useState(FALLBACK);
  const [chosenView, setView] = useState<View>("chat");
  const [chosen, setChosen] = useState<ChatDomain | null>(null);
  const domain = chosen ?? settings.domain.default;
  // The collection on the screen. Sent along, because the server may have opened another one
  const known = useRef<string | null>(null);
  const chat = useChat(settings.limits, known);
  const comparison = useCompare(known);
  const isAnswering = chat.isAnswering || comparison.isComparing;
  const [changed, setChanged] = useState<ChangedSettings>({});
  const jobs = useJob(isAnswering);
  const documents = useDocuments(settings.limits, jobs, known);
  const isWaiting = jobs.job !== null;
  const status = useStatus(isAnswering || isWaiting);
  // An unreachable server says nothing about the copy, so the view stays
  const canCompare = status ? status.compare : chosenView === "compare";
  const view = chosenView === "compare" && !canCompare ? "chat" : chosenView;
  const isChat = view === "chat";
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
  const { clear: clearComparison } = comparison;
  useEffect(() => {
    if (collection === null) return;
    const hasChanged = known.current !== null && known.current !== collection;
    known.current = collection;
    if (!hasChanged) return;
    forget();
    const start = async () => {
      clearComparison();
      await reload();
    };
    void start();
  }, [collection, forget, clearComparison, reload]);

  const ask = (question: string) => {
    if (!jobs.isBlocked) chat.ask(question, { domain, ...changed });
  };
  const askAgain = ({ summaryOf, question }: Exchange) => {
    if (summaryOf === null) ask(question);
    else if (!jobs.isBlocked) chat.summarise(summaryOf);
  };

  const waitReason = jobs.job && WAIT_REASONS[jobs.job];

  return (
    <>
      <div aria-hidden="true" className="absolute inset-x-0 top-0 h-1 bg-decor" />
      <main className={`mx-auto flex min-h-screen flex-col px-4 pt-1 ${view === "compare" ? "max-w-6xl" : "max-w-3xl"}`}>
        <header className="space-y-3 border-b border-line py-4">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
            <h1 aria-label="RAG-404" className="text-xl font-semibold">
              RAG<span aria-hidden="true" className="text-decor">{"//"}</span>404
            </h1>
            <span className="rounded-look bg-accent px-2 py-1 text-xs font-medium text-on-accent">
              Offline: your documents stay on this computer
            </span>
            <nav aria-label="Views" className="ml-auto flex">
              {VIEWS.filter(([name]) => name !== "compare" || canCompare).map(([name, label]) => (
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
            {view !== "results" && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <DomainSelect value={domain} options={settings.domain.options} onChange={setChosen} />
                {isChat && (
                  <button
                    type="button"
                    onClick={chat.clear}
                    className="rounded-look border border-control bg-surface px-3 py-1.5 hover:bg-page"
                  >
                    New chat
                  </button>
                )}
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
            isAnswering={isAnswering}
            jobs={jobs}
            collection={collection}
            onCollectionOpened={async (name) => {
              known.current = name;
              chat.forget();
              comparison.clear();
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
              blockedReason={comparison.isComparing ? COMPARING : waitReason}
              onAsk={ask}
              onStop={chat.stop}
            />
          </div>
        </div>
        {view === "compare" && (
          <Compare
            comparison={comparison}
            domain={domain}
            limit={settings.limits.question_chars}
            blockedReason={chat.isAnswering ? CHATTING : waitReason}
          />
        )}
        {view === "results" && <Results />}
      </main>
    </>
  );
}
