import { useEffect, useRef, useState } from "react";
import { isSendKey } from "../lib/question-keys";
import { ActionButton } from "./ActionButton";

/** Properties of {@link Question}. */
export interface QuestionProps {
  text: string;
  limit: number;
  /** How many questions and summaries came after this one. */
  laterCount: number;
  canAsk: boolean;
  /** Ask the new text in place of this question. */
  onEdit: (text: string) => void;
}

function describeLoss(laterCount: number): string {
  if (laterCount === 0) return "The old answer will be removed.";
  return `The old answer and the ${laterCount === 1 ? "question" : `${laterCount} questions`} after it will be removed.`;
}

/** A question of the chat, which can be changed in its place and asked again. */
export function Question({ text, limit, laterCount, canAsk, onEdit }: QuestionProps) {
  const [draft, setDraft] = useState<string | null>(null);
  const isEditing = draft !== null;
  const field = useRef<HTMLTextAreaElement>(null);
  const editButton = useRef<HTMLButtonElement>(null);
  const wasEditing = useRef(false);

  useEffect(() => {
    if (isEditing) field.current?.focus();
    else if (wasEditing.current) editButton.current?.focus();
    wasEditing.current = isEditing;
  }, [isEditing]);

  if (!isEditing) {
    return (
      <div className="ml-auto flex w-fit max-w-[85%] flex-col items-end gap-1">
        <h2 className="max-w-full rounded-look border border-line bg-surface px-3 py-2 font-medium whitespace-pre-wrap">{text}</h2>
        <ActionButton ref={editButton} isOff={!canAsk} onClick={() => setDraft(text)}>Edit</ActionButton>
      </div>
    );
  }

  const count = Array.from(draft).length;
  const canSave = canAsk && draft.trim() !== "" && count <= limit;
  const save = () => {
    if (canSave) onEdit(draft);
  };
  return (
    <div className="space-y-2">
      <textarea
        ref={field}
        aria-label="Edit question"
        value={draft}
        rows={3}
        onChange={(event) => setDraft(event.currentTarget.value)}
        onKeyDown={(event) => {
          if (event.key === "Escape" && !event.nativeEvent.isComposing) setDraft(null);
          if (!isSendKey(event)) return;
          event.preventDefault();
          save();
        }}
        className="block w-full resize-y rounded-look border border-control bg-surface px-3 py-2 text-text"
      />
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p className="min-w-0 flex-1 basis-48 text-sm text-muted">{describeLoss(laterCount)}</p>
        <div className="flex gap-2">
          <ActionButton look="main" isOff={!canSave} onClick={save}>Save and ask</ActionButton>
          <ActionButton onClick={() => setDraft(null)}>Cancel</ActionButton>
        </div>
      </div>
      {count > limit && <p role="alert" className="text-sm font-semibold text-error">Too long: {count} of {limit} characters</p>}
    </div>
  );
}
