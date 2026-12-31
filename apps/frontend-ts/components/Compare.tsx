import type { ReactNode } from "react";
import type { CompareSetup } from "../lib/api-types";
import { type CompareChoices, SETUPS, type UseCompareResult } from "../lib/use-compare";
import { Answer } from "./Answer";
import { Disclaimer } from "./Disclaimer";
import { QuestionBox } from "./QuestionBox";

const DESCRIPTIONS: Record<CompareSetup, string> = {
  basic: "Chunks by sentences, vector search only",
  full: "Recursive chunks, hybrid search, HyDE, re-ranking",
};

/** Properties of {@link Compare}. */
export interface CompareProps {
  comparison: UseCompareResult;
  choices: CompareChoices;
  /** Most characters of a question. */
  limit: number;
  /** Why nothing can be asked now. */
  blockedReason: string | null;
  /** Shown beside the button of the question. */
  children?: ReactNode;
  /** Shown above that button. */
  note?: ReactNode;
}

/** One question answered by both evaluated setups, side by side on a wide screen. */
export function Compare({ comparison, choices, limit, blockedReason, children, note }: CompareProps) {
  const { exchanges, isComparing, compare, stop } = comparison;
  const ask = (question: string) => {
    if (blockedReason === null) compare(question, choices);
  };
  return (
    <section aria-label="Compare" className="space-y-5 py-5">
      <p className="text-sm text-muted">
        Both setups answer the same question with the settings they were measured with, one after the other. One question
        proves little: the measured difference is under Results. Their scores use different scales.
      </p>
      <QuestionBox limit={limit} answering={isComparing} blockedReason={blockedReason} onAsk={ask} onStop={stop} note={note}>
        {children}
      </QuestionBox>
      <Disclaimer domain={choices.domain} />
      {exchanges[0] && <p className="font-medium whitespace-pre-wrap wrap-anywhere">{exchanges[0].question}</p>}
      {exchanges.length > 0 && (
        <div className="grid gap-6 lg:grid-cols-2">
          {SETUPS.map((setup, index) => {
            const exchange = exchanges[index];
            const time = exchange?.latencyMs == null ? "" : ` · ${(exchange.latencyMs / 1000).toFixed(1)} s`;
            return (
              <div key={setup} className="min-w-0 space-y-3 lg:row-span-2 lg:grid lg:grid-rows-subgrid lg:gap-y-3 lg:space-y-0">
                <p className="text-sm text-muted">{DESCRIPTIONS[setup]}</p>
                {exchange ? (
                  <Answer exchange={exchange} heading={`${setup}${time}`} canAsk={!isComparing && blockedReason === null} onAskAgain={({ question }) => ask(question)} />
                ) : (
                  <div className="space-y-3">
                    <h2 className="rounded-look border border-line bg-surface px-3 py-2 font-medium">{setup}</h2>
                    <p className="text-muted">{isComparing ? "Starts when basic is done." : "Not started."}</p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
