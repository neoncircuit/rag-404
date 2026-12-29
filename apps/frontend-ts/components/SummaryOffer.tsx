import { useEffect, useRef, useState } from "react";
import type { SummaryTarget } from "../lib/chat-state";
import { ActionButton } from "./ActionButton";

/** Properties of {@link SummaryOffer}. */
export interface SummaryOfferProps {
  question: string;
  documents: SummaryTarget[];
  isOff: boolean;
  onSummarise: (target: SummaryTarget) => void;
  onAskAnyway: () => void;
  onClose: () => void;
}

/** Shown instead of an answer when a question asks for a summary of a whole document. */
export function SummaryOffer({ question, documents, isOff, onSummarise, onAskAnyway, onClose }: SummaryOfferProps) {
  const [chosenId, setChosenId] = useState<string | null>(null);
  const chosen = documents.find(({ document_id }) => document_id === chosenId) ?? documents[0];
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => button.current?.focus(), [question]);

  return (
    <div role="group" aria-label="Summary offer" className="space-y-2 rounded-look border border-accent bg-surface px-3 py-2 text-sm wrap-anywhere">
      <p><strong>“{question}” needs the whole document.</strong> An answer here uses only a few passages and can mix up cases. A summary reads everything, which can take minutes. Check names and dates in it as well.</p>
      {documents.length > 1 && (
        <select
          aria-label="Document to summarise"
          value={chosen?.document_id}
          onChange={(event) => setChosenId(event.currentTarget.value)}
          className="block w-full rounded-look border border-control bg-surface px-2 py-1.5 text-text"
        >
          {documents.map(({ document_id, filename }) => <option key={document_id} value={document_id}>{filename}</option>)}
        </select>
      )}
      <div className="flex flex-wrap gap-2">
        {chosen && (
          <ActionButton ref={button} look="main" isOff={isOff} onClick={() => onSummarise({ document_id: chosen.document_id, filename: chosen.filename })}>
            Summarise {chosen.filename}
          </ActionButton>
        )}
        <ActionButton isOff={isOff} onClick={onAskAnyway}>Ask anyway</ActionButton>
        <ActionButton onClick={onClose}>Close</ActionButton>
      </div>
    </div>
  );
}
