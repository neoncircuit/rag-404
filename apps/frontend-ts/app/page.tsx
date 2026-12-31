"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Answer } from "../components/Answer";
import { ChatList } from "../components/ChatList";
import { Compare } from "../components/Compare";
import { Disclaimer } from "../components/Disclaimer";
import { Documents } from "../components/Documents";
import { DomainSelect } from "../components/DomainSelect";
import { Elsewhere } from "../components/Elsewhere";
import { GuardSwitch } from "../components/GuardSwitch";
import { LookControls } from "../components/LookControls";
import { ModelMenu, ModelNote } from "../components/ModelMenu";
import { Question } from "../components/Question";
import { QuestionBox } from "../components/QuestionBox";
import { Results } from "../components/Results";
import { Settings } from "../components/Settings";
import { Sidebar, type View } from "../components/Sidebar";
import { SummaryOffer } from "../components/SummaryOffer";
import { type PanelName, TopBar } from "../components/TopBar";
import { TypeFilter } from "../components/TypeFilter";
import type { SummaryTarget } from "../lib/chat-state";
import { type Chat, fits } from "../lib/chats-state";
import { openCollection } from "../lib/library-api";
import { stopSpeech } from "../lib/speech";
import { offeredTypes } from "../lib/type-filter";
import { useAsking } from "../lib/use-asking";
import { useChats } from "../lib/use-chats";
import { useChoices } from "../lib/use-choices";
import { useCollection } from "../lib/use-collection";
import { useCompare } from "../lib/use-compare";
import { useDocuments } from "../lib/use-documents";
import { useFollow } from "../lib/use-follow";
import { useIsNarrow } from "../lib/use-is-narrow";
import { useJob } from "../lib/use-job";
import { useLook } from "../lib/use-look";
import { useModels } from "../lib/use-models";
import { useStatus } from "../lib/use-status";
import { CHATTING, COMPARING, OTHER_CHAT, WAIT_REASONS } from "../lib/wait-reasons";

/** The page: chats with their documents, a comparison of the two setups, and the evaluation results. */
export default function Home() {
  const [chosenView, setView] = useState<View>("chat");
  const [chosenPanel, setPanel] = useState<PanelName | null | undefined>(undefined);
  const [isMenuOpen, setMenuOpen] = useState(false);
  const { settings, domain, guard, types, choices, changed, ...choose } = useChoices();
  // The collection on the screen. Sent along, because the server may have opened another one
  const known = useRef<string | null>(null);
  const { chats, openChat, answeringId, ...chat } = useChats(settings.limits, known);
  const comparison = useCompare(known);
  const isAnswering = answeringId !== null || comparison.isComparing;
  const jobs = useJob(isAnswering);
  const documents = useDocuments(settings.limits, jobs, known);
  const status = useStatus(isAnswering || jobs.job !== null);
  const models = useModels(jobs, status?.model ?? null, isAnswering);
  const { reload } = documents;
  const { clear: clearComparison } = comparison;
  const refresh = useCallback(async () => {
    clearComparison();
    await reload();
  }, [clearComparison, reload]);
  const { opened, enter } = useCollection(status?.collection ?? null, known, refresh);
  const [problem, setProblem] = useState<string | null>(null);
  const isElsewhere = openChat !== null && !fits(openChat, opened);

  // An unreachable server says nothing about the copy, so the view stays
  const canCompare = status ? status.compare : chosenView === "compare";
  const view = chosenView === "compare" && !canCompare ? "chat" : chosenView;
  const isNarrow = useIsNarrow();
  const panel = chosenPanel === undefined && documents.startedEmpty ? "documents" : (chosenPanel ?? null);
  const isCovered = isNarrow && panel !== null;
  const isChat = view === "chat" && !isCovered;
  const look = useLook();
  const exchanges = openChat?.exchanges ?? [];
  useFollow(exchanges, `${openChat?.id}:${exchanges.at(-1)?.id}`, isChat);

  useEffect(() => {
    if (!isChat) stopSpeech(); // Its button is out of sight
  }, [isChat]);

  const box = useRef<HTMLTextAreaElement>(null);
  const [starts, setStarts] = useState(0);
  useEffect(() => {
    if (starts > 0) box.current?.focus();
  }, [starts]);

  /** Bring one part to the front. Where there is little room, menu and panel make way. */
  const show = (next: View) => {
    setView(next);
    setMenuOpen(false);
    if (isNarrow) setPanel(null);
  };
  const startChat = () => {
    chat.open(null);
    show("chat");
    setStarts(starts + 1);
  };
  const openCollectionOf = ({ collection }: Chat) => {
    if (collection === null) return;
    void jobs.run("collection", async () => {
      setProblem(null);
      const result = await openCollection(collection);
      if (result.ok) await enter(result.value.current);
      else setProblem(result.error.message);
    });
  };
  const openListed = (next: Chat) => {
    setProblem(null);
    chat.open(next.id);
    show("chat");
    if (!fits(next, opened)) openCollectionOf(next);
  };
  const canAsk = !jobs.isBlocked && !isElsewhere;
  const stored = documents.list.state === "ready" ? documents.list.documents : [];
  const asking = useAsking({
    chat,
    chatId: openChat?.id ?? null,
    canAsk,
    hasDocuments: stored.length > 0,
    settings: { ...choices, ...changed, ...(types.length > 0 ? { document_types: types } : {}) },
    onLeave: () => setStarts(starts + 1),
  });
  const summarise = (target: SummaryTarget) => {
    chat.summarise(target);
    show("chat");
  };

  const offered = offeredTypes(stored, settings.document_types, types);
  const guardSwitch = guard !== null && <GuardSwitch isOn={guard} onChange={choose.setGuard} />;
  const waitReason = jobs.job && WAIT_REASONS[jobs.job];
  const isWritingHere = answeringId !== null && answeringId === openChat?.id;
  const otherAnswer = comparison.isComparing ? COMPARING : answeringId !== null && !isWritingHere ? OTHER_CHAT : null;
  const chatCollection = openChat?.collection ?? opened;

  return (
    <div className="flex min-h-dvh max-md:flex-col">
      <Sidebar view={view} canCompare={canCompare} status={status} isMenuOpen={isMenuOpen} onMenuChange={setMenuOpen} onViewChange={show} onNewChat={startChat}>
        <ChatList
          chats={chats}
          openId={view === "chat" ? (openChat?.id ?? null) : null}
          answeringId={answeringId}
          onOpen={openListed}
          onRename={chat.rename}
          onDelete={(id) => {
            chat.remove(id);
            setStarts(starts + 1); // Its buttons are gone, so the keyboard focus needs a new place
          }}
        />
      </Sidebar>
      <div className="flex min-w-0 grow flex-col">
        <TopBar
          title={view === "chat" ? (openChat?.name ?? "New chat") : view === "compare" ? "Compare the two setups" : "Measured results"}
          detail={view === "chat" && chatCollection ? `Collection: ${chatCollection}` : null}
          documentCount={documents.list.state === "ready" ? documents.list.documents.length : null}
          panel={panel}
          onPanelChange={setPanel}
        />
        <p role="status" className="sr-only">{documents.announcement}</p>
        <div className="flex grow">
          {panel !== null && (
            <aside aria-label="Side panel" className="w-full min-w-0 px-4 lg:sticky lg:top-14 lg:order-last lg:max-h-[calc(100dvh-3.5rem)] lg:w-80 lg:shrink-0 lg:self-start lg:overflow-y-auto lg:border-l lg:border-line">
              {panel === "documents" ? (
                <Documents
                  documents={documents}
                  limits={settings.limits}
                  types={settings.document_types}
                  isAnswering={isAnswering}
                  jobs={jobs}
                  collection={opened}
                  onCollectionOpened={async (name) => {
                    if (openChat && !fits(openChat, name)) chat.open(null);
                    await enter(name);
                  }}
                  onSummarise={summarise}
                />
              ) : (
                <Settings ranges={settings.ranges} changed={changed} status={status} onChange={choose.setChanged}>
                  <DomainSelect value={domain} options={settings.domain.options} onChange={choose.setDomain} />
                  <LookControls look={look.look} onSchemeChange={look.setScheme} onModeChange={look.setMode} />
                </Settings>
              )}
            </aside>
          )}
          <main hidden={isCovered} className="min-w-0 grow px-4">
            {/* Only hidden, so typed text and the reader's place stay */}
            <div hidden={!isChat} className="mx-auto flex min-h-full max-w-3xl flex-col">
              {!openChat && <p className="pt-6 text-muted">Ask your first question. The answer comes only from the documents of the open collection.</p>}
              <section aria-label="Conversation" className="grow space-y-8 py-6">
                {exchanges.map((exchange, at) => (
                  <Answer
                    key={exchange.id}
                    exchange={exchange}
                    title={exchange.summaryOf ? undefined : (
                      <Question text={exchange.question} limit={settings.limits.question_chars} laterCount={exchanges.length - at - 1} canAsk={canAsk} onEdit={(text) => asking.edit(exchange.id, text)} />
                    )}
                    canAsk={canAsk}
                    onAskAgain={asking.askAgain}
                  />
                ))}
              </section>
              <div className="sticky bottom-0 space-y-2 border-t border-line bg-page py-3">
                <Disclaimer domain={domain} />
                {isElsewhere && openChat.collection && !waitReason && (
                  <Elsewhere collection={openChat.collection} problem={problem} isOff={jobs.isBlocked} onOpen={() => openCollectionOf(openChat)} />
                )}
                {asking.offered !== null && (
                  <SummaryOffer
                    question={asking.offered}
                    documents={stored}
                    isOff={!canAsk}
                    onSummarise={asking.summarise}
                    onAskAnyway={asking.askAnyway}
                    onClose={asking.close}
                  />
                )}
                {offered.length > 0 && <TypeFilter types={offered} chosen={types} onChange={choose.setTypes} />}
                <QuestionBox
                  boxRef={box}
                  limit={settings.limits.question_chars}
                  answering={isWritingHere}
                  isBlocked={isElsewhere}
                  blockedReason={otherAnswer ?? waitReason}
                  onAsk={asking.ask}
                  onStop={chat.stop}
                  note={<ModelNote models={models} />}
                >
                  {guardSwitch}
                  <ModelMenu models={models} opens="up" />
                </QuestionBox>
              </div>
            </div>
            {view === "compare" && (
              <div className="mx-auto max-w-6xl">
                <Compare comparison={comparison} choices={choices} limit={settings.limits.question_chars} blockedReason={answeringId !== null ? CHATTING : waitReason} note={<ModelNote models={models} />}>
                  {guardSwitch}
                  <ModelMenu models={models} opens="down" />
                </Compare>
              </div>
            )}
            {view === "results" && <div className="mx-auto max-w-3xl"><Results /></div>}
          </main>
        </div>
      </div>
    </div>
  );
}
