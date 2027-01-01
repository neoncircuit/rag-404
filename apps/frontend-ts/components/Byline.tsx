import type { Exchange } from "../lib/chat-state";

/** Start of the line that names the model of a text. */
export const WRITTEN_BY = "Written by the AI model";

/** Say what happens now. Names the model only while it works on the text, not during the search. */
function describeWork({ summaryOf, progress, answer, model }: Exchange): string | null {
  if (model && answer === "" && progress) {
    return `The AI model ${model} is ${progress.stage === "read" ? "reading section" : "combining part"} ${progress.step} of ${progress.steps}…`;
  }
  if (model) return `The AI model ${model} is writing the ${summaryOf ? "summary" : "answer"}…`;
  if (answer !== "") return null; // A refusal, which no model writes
  return summaryOf ? "Preparing the summary…" : "Searching your documents…";
}

/** Properties of {@link Byline}. */
export interface BylineProps {
  exchange: Exchange;
  /** Shown after the name, or null to leave it out. */
  latencyMs: number | null;
}

/** Line above an answer: what the app does now, then which model wrote the text. */
export function Byline({ exchange, latencyMs }: BylineProps) {
  const { state, answer, model } = exchange;
  if (state === "streaming") {
    const work = describeWork(exchange);
    return work && <p role="status" className="text-sm">{work}</p>;
  }
  if (!model || answer === "") return null;
  return <p className="text-sm">{WRITTEN_BY} {model}{latencyMs !== null && ` · ${(latencyMs / 1000).toFixed(1)} s`}</p>;
}
