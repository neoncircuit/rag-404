import { useEffect, useState } from "react";
import { OVERVIEW_LABEL, type Source } from "../lib/api-types";
import { ActionButton } from "./ActionButton";
import { WRITTEN_BY } from "./Byline";

/** Properties of {@link CopyAnswer}. */
export interface CopyAnswerProps {
  text: string;
  sources: Source[];
  /** Copied before the text, so that it is not lost elsewhere. */
  warning?: string;
  /** Model that wrote the text. */
  model?: string | null;
}

const SHOWN_MS = 2500;
const LABELS = { idle: "Copy", done: "Copied", failed: "Could not copy" };
const ANNOUNCEMENTS = { idle: "", done: "The answer was copied.", failed: "The answer could not be copied." };

function toPlainText({ text, sources, warning, model }: CopyAnswerProps): string {
  const list = sources.map(({ index, filename, page, region }) => {
    const place = region === "overview" ? `, ${OVERVIEW_LABEL}` : page === null ? "" : `, page ${page}`;
    return `[${index}] ${filename}${place}`;
  });
  const parts = [warning, text.replace(/\*\*([^*\n]+)\*\*/g, "$1").trim(), list.length > 0 ? ["Sources:", ...list].join("\n") : undefined, model ? `${WRITTEN_BY} ${model}` : undefined];
  return parts.filter((part) => part !== undefined).join("\n\n");
}

/** Button that copies an answer together with the names of its sources. */
export function CopyAnswer(props: CopyAnswerProps) {
  const [state, setState] = useState<keyof typeof LABELS>("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), SHOWN_MS);
    return () => clearTimeout(timer);
  }, [state]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(toPlainText(props));
      setState("done");
    } catch {
      setState("failed"); // Not allowed, or no clipboard at this address
    }
  };
  return (
    <>
      <ActionButton onClick={() => void copy()}>{LABELS[state]}</ActionButton>
      <span role="status" className="sr-only">{ANNOUNCEMENTS[state]}</span>
    </>
  );
}
