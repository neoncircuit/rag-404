import type { ReactNode } from "react";
import type { Exchange } from "../lib/chat-state";
import { typeLabel } from "../lib/documents-api";
import { AnswerMetrics } from "./AnswerMetrics";
import { Byline } from "./Byline";
import { CopyAnswer } from "./CopyAnswer";
import { ReadAloud } from "./ReadAloud";
import { SourceList } from "./SourceList";

/** Properties of {@link Answer}. */
export interface AnswerProps {
  exchange: Exchange;
  /** Shown in place of the question. It names the time, so the figures leave it out. */
  heading?: string;
  /** The question as an element that can be edited. Without it the text is shown. */
  title?: ReactNode;
  /** Whether a question can be sent now. */
  canAsk: boolean;
  onAskAgain: (exchange: Exchange) => void;
}

/** The search may have used the model before, so this speaks of the answer only. */
const NOT_ASKED = "The AI model was not asked to write an answer.";
const WARNING = "rounded-look border-l-4 border-warn bg-warn-bg px-3 py-2 text-warn-text";

/** Model text is never trusted: only bold is interpreted, everything else is shown as typed. */
function TextWithBold({ text }: { text: string }) {
  return text.split(/(\*\*[^*\n]+\*\*)/).map((part, index) =>
    index % 2 === 1 ? <strong key={index}>{part.slice(2, -2)}</strong> : part,
  );
}

/** One question or summary with its answer, sources and warnings. */
export function Answer({ exchange, heading, title, canAsk, onAskAgain }: AnswerProps) {
  const { question, summaryOf, types, answer, sources, state, refusal, validation, latencyMs, usage, model, error } = exchange;
  const what = summaryOf ? "summary" : "answer";
  const safetyWarning = `Safety warning. ${summaryOf ? "Check this summary against the document." : "Check this answer against the sources."}`;
  const takenAlong = validation?.passed === false ? safetyWarning : undefined;
  const time = heading ? null : latencyMs;
  return (
    <article className="space-y-3 wrap-anywhere">
      {title ?? <h2 className={`rounded-look border border-line bg-surface px-3 py-2 font-medium whitespace-pre-wrap ${heading ? "" : "ml-auto w-fit max-w-[85%]"}`}>{heading ?? question}</h2>}
      {types && <p className="text-sm text-muted">Searched only: {types.map(typeLabel).join(", ")}</p>}
      {refusal === "low_confidence" && (
        <p role="alert" className={WARNING}>
          <strong>404: answer not found</strong> {types ? "Not enough evidence in the chosen document types. Other documents were not searched." : "Not enough evidence in your documents."} {NOT_ASKED}
        </p>
      )}
      {refusal === "blocked_question" && (
        <p role="alert" className={WARNING}>
          <strong>Question refused</strong> It tells the app to ignore your documents or to state a given claim. {NOT_ASKED}
        </p>
      )}
      <Byline exchange={exchange} latencyMs={time} />
      {answer !== "" && <div className="leading-relaxed whitespace-pre-wrap"><TextWithBold text={answer} /></div>}
      {state === "stopped" && <p className="text-sm text-muted">Stopped. This {what} is incomplete.</p>}
      {validation?.passed === false && (
        <div role="alert" className={WARNING}>
          <strong>{safetyWarning}</strong>
          <ul className="list-disc pl-5">
            {validation.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
          </ul>
        </div>
      )}
      {validation?.passed === true && validation.warnings.length > 0 && (
        <p role="note" className="text-sm text-muted">Note: {validation.warnings.join("; ")}</p>
      )}
      {error && (
        <div role="alert" className={`${WARNING} flex flex-wrap items-center justify-between gap-3`}>
          <p>{error.code === "busy" ? "The app is busy with another answer or a document. Please wait a moment." : error.message}</p>
          <button
            type="button"
            disabled={!canAsk}
            onClick={() => onAskAgain(exchange)}
            className="rounded-look border border-control bg-surface px-3 py-1.5 text-sm text-text hover:bg-page disabled:opacity-50"
          >
            {summaryOf ? "Try again" : "Ask again"}
          </button>
        </div>
      )}
      {state === "done" && answer !== "" && (
        <div className="flex flex-wrap items-center gap-2">
          <CopyAnswer text={answer} sources={sources} warning={takenAlong} model={model} />
          <ReadAloud text={answer} warning={takenAlong} />
        </div>
      )}
      {sources.length > 0 && <SourceList sources={sources} />}
      {usage && <AnswerMetrics usage={usage} latencyMs={model ? null : time} />}
    </article>
  );
}
