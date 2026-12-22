import { useState, type KeyboardEvent } from "react";

/** Properties of {@link QuestionBox}. */
export interface QuestionBoxProps {
  limit: number;
  answering: boolean;
  onAsk: (question: string) => void;
  onStop: () => void;
}

/** Question entry that handles Enter, Shift+Enter and IME composition. */
export function QuestionBox({ limit, answering, onAsk, onStop }: QuestionBoxProps) {
  const [value, setValue] = useState("");
  const count = Array.from(value).length;
  const canSend = !answering && value.trim().length > 0 && count <= limit;

  const send = (): void => {
    if (!canSend) return;
    onAsk(value);
    setValue("");
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (event.key !== "Enter" || event.shiftKey) return;
    // 229: Safari reports the Enter that confirms a suggestion this way, after composing has ended
    if (event.nativeEvent.isComposing || event.keyCode === 229) return;
    event.preventDefault();
    send();
  };

  return (
    <div>
      <label htmlFor="question" className="mb-1 block text-sm font-medium">Question</label>
      <textarea
        id="question"
        value={value}
        onChange={(event) => setValue(event.currentTarget.value)}
        onKeyDown={handleKeyDown}
        rows={2}
        aria-describedby="question-count"
        className="block w-full resize-y rounded border border-gray-400 px-3 py-2"
      />
      <div className="mt-2 flex items-center justify-between gap-4">
        <p id="question-count" className={`text-sm ${count > limit ? "font-semibold text-red-700" : "text-gray-600"}`}>
          {count > limit ? `Too long: ${count} of ${limit} characters` : `${count} of ${limit} characters`}
        </p>
        {answering ? (
          <button type="button" onClick={onStop} className="rounded border border-gray-700 px-4 py-2 font-medium hover:bg-gray-100">Stop</button>
        ) : (
          <button type="button" onClick={send} disabled={!canSend} className="rounded bg-gray-900 px-4 py-2 font-medium text-white hover:bg-gray-700 disabled:opacity-40">Send</button>
        )}
      </div>
    </div>
  );
}
