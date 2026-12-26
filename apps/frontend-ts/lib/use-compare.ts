import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import type { CompareRequest, CompareSetup } from "./api-types";
import { chatReducer, type Exchange } from "./chat-state";
import { streamCompare } from "./chat-stream";
import type { ShownCollection } from "./request";

/** The two setups, in the order they answer. The position is the id of the answer. */
export const SETUPS: CompareSetup[] = ["basic", "full"];

/** What the user can choose for a comparison. The rest is as it was measured. */
export type CompareChoices = Omit<CompareRequest, "question" | "setup">;

/** Values and actions exposed to the compare view. */
export interface UseCompareResult {
  /** Answers that have started, `basic` first. */
  exchanges: Exchange[];
  isComparing: boolean;
  compare: (question: string, choices: CompareChoices) => void;
  stop: () => void;
  clear: () => void;
}

/**
 * Answer one question with both setups, one after the other, because the server writes one answer at a time.
 *
 * @param shown - Collection that the questions are meant for.
 * @returns The latest comparison and its actions. A failed first answer ends it.
 */
export function useCompare(shown: ShownCollection): UseCompareResult {
  const [exchanges, dispatch] = useReducer(chatReducer, []);
  const [isComparing, setComparing] = useState(false);
  const running = useRef<{ id: number; controller: AbortController } | null>(null);

  const stop = useCallback(() => {
    if (!running.current) return;
    const { id, controller } = running.current;
    running.current = null;
    controller.abort();
    setComparing(false);
    dispatch({ type: "stop", id });
  }, []);

  const clear = useCallback(() => {
    stop();
    dispatch({ type: "clear" });
  }, [stop]);

  const compare = (question: string, choices: CompareChoices) => {
    if (running.current || question.trim() === "") return;
    const controller = new AbortController();
    const { signal } = controller;
    setComparing(true);
    dispatch({ type: "clear" });

    const answer = async (id: number): Promise<void> => {
      const setup = SETUPS[id];
      if (setup === undefined) {
        running.current = null;
        setComparing(false);
        return;
      }
      running.current = { id, controller };
      dispatch({ type: "start", id, question, summaryOf: null });
      for await (const event of streamCompare({ question, setup, ...choices }, { signal, collection: shown.current })) {
        if (signal.aborted) return;
        if (event.type === "error") {
          running.current = null;
          setComparing(false);
          dispatch({ type: "error", id, error: { code: event.code, message: event.message } });
          return;
        }
        dispatch({ ...event, id });
      }
      if (!signal.aborted) await answer(id + 1);
    };
    void answer(0);
  };

  useEffect(() => stop, [stop]); // Leaving the page

  return { exchanges, isComparing, compare, stop, clear };
}
