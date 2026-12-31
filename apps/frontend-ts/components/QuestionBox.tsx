import { type KeyboardEvent, type ReactNode, type Ref, useId, useState } from "react";
import { isSendKey } from "../lib/question-keys";

/** Properties of {@link QuestionBox}. */
export interface QuestionBoxProps {
  limit: number;
  answering: boolean;
  /** Why a question cannot be sent now. Typing stays possible. */
  blockedReason: string | null;
  /** Whether nothing can be sent for a reason that is shown elsewhere. */
  isBlocked?: boolean;
  boxRef?: Ref<HTMLTextAreaElement>;
  onAsk: (question: string) => void;
  onStop: () => void;
  /** Shown beside the button. */
  children?: ReactNode;
  /** Shown between the text and the button. */
  note?: ReactNode;
}

/** Question entry that handles Enter, Shift+Enter and IME composition. */
export function QuestionBox({ limit, answering, blockedReason, isBlocked = false, boxRef, onAsk, onStop, children, note }: QuestionBoxProps) {
  const id = useId(); // The compare view has a box of its own
  const [value, setValue] = useState("");
  const count = Array.from(value).length;
  const canSend = !answering && !isBlocked && blockedReason === null && value.trim().length > 0 && count <= limit;

  const send = (): void => {
    if (!canSend) return;
    onAsk(value);
    setValue("");
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (!isSendKey(event)) return;
    event.preventDefault();
    send();
  };

  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">Question</label>
      <textarea
        ref={boxRef}
        id={id}
        value={value}
        onChange={(event) => setValue(event.currentTarget.value)}
        onKeyDown={handleKeyDown}
        rows={2}
        aria-describedby={`${id}-count`}
        className="block w-full resize-y rounded-look border border-control bg-surface px-3 py-2 text-text"
      />
      {blockedReason && <p className="mt-2 text-sm text-muted">{blockedReason}</p>}
      {note && <div className="mt-2 space-y-1 wrap-anywhere empty:hidden">{note}</div>}
      <div className="relative mt-2 flex flex-wrap items-center gap-x-4 gap-y-2">
        <p id={`${id}-count`} className={`text-sm ${count > limit ? "font-semibold text-error" : "text-muted"}`}>
          {count > limit ? `Too long: ${count} of ${limit} characters` : `${count} of ${limit} characters`}
        </p>
        <div className="ml-auto flex flex-wrap items-center justify-end gap-x-4 gap-y-2">
          {children}
          {answering ? (
            <button type="button" onClick={onStop} className="rounded-look border border-control bg-surface px-4 py-2 font-medium hover:bg-page">Stop</button>
          ) : (
            <button type="button" onClick={send} disabled={!canSend} className="rounded-look bg-accent px-4 py-2 font-medium text-on-accent hover:opacity-90 disabled:opacity-40">Send</button>
          )}
        </div>
      </div>
    </div>
  );
}
