import type { Exchange } from "../lib/chat-state";
import { SourceList } from "./SourceList";

/** Properties of {@link Answer}. */
export interface AnswerProps {
  exchange: Exchange;
  /** Whether a question can be sent now. */
  canAsk: boolean;
  onAskAgain: (question: string) => void;
}

const WARNING = "rounded border-l-4 border-amber-500 bg-amber-50 px-3 py-2";

/** Model text is never trusted: only bold is interpreted, everything else is shown as typed. */
function TextWithBold({ text }: { text: string }) {
  return text.split(/(\*\*[^*\n]+\*\*)/).map((part, index) =>
    index % 2 === 1 ? <strong key={index}>{part.slice(2, -2)}</strong> : part,
  );
}

/** One question with its answer, sources and warnings. */
export function Answer({ exchange, canAsk, onAskAgain }: AnswerProps) {
  const { question, answer, sources, state, refusal, validation, error } = exchange;
  return (
    <article className="space-y-3 wrap-anywhere">
      <h2 className="rounded bg-gray-100 px-3 py-2 font-medium whitespace-pre-wrap">{question}</h2>
      {refusal === "low_confidence" && (
        <p role="alert" className={WARNING}><strong>Not enough evidence in your documents</strong></p>
      )}
      {answer !== "" && <div className="leading-relaxed whitespace-pre-wrap"><TextWithBold text={answer} /></div>}
      {state === "streaming" && answer === "" && (
        <p role="status" className="text-gray-600">{sources.length > 0 ? "Writing the answer…" : "Searching your documents…"}</p>
      )}
      {state === "stopped" && <p className="text-sm text-gray-600">Stopped. This answer is incomplete.</p>}
      {validation?.passed === false && (
        <div role="alert" className={WARNING}>
          <strong>Safety warning. Check this answer against the sources.</strong>
          <ul className="list-disc pl-5">
            {validation.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
          </ul>
        </div>
      )}
      {validation?.passed === true && validation.warnings.length > 0 && (
        <p role="note" className="text-sm text-gray-600">Note: {validation.warnings.join("; ")}</p>
      )}
      {error && (
        <div role="alert" className={`${WARNING} flex flex-wrap items-center justify-between gap-3`}>
          <p>{error.code === "busy" ? "Another answer is still being written. Please wait a moment." : error.message}</p>
          <button
            type="button"
            disabled={!canAsk}
            onClick={() => onAskAgain(question)}
            className="rounded border border-gray-500 bg-white px-3 py-1.5 text-sm hover:bg-gray-100 disabled:opacity-50"
          >
            Ask again
          </button>
        </div>
      )}
      {sources.length > 0 && <SourceList sources={sources} />}
    </article>
  );
}
