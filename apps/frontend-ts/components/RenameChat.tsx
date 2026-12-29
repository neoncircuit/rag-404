import { type FormEvent, useEffect, useRef, useState } from "react";
import { ActionButton } from "./ActionButton";

/** Properties of {@link RenameChat}. */
export interface RenameChatProps {
  name: string;
  onRename: (name: string) => void;
}

const MAX_NAME_CHARS = 100;

/** Rename the open chat. */
export function RenameChat({ name, onRename }: RenameChatProps) {
  const [draft, setDraft] = useState<string | null>(null);
  const isRenaming = draft !== null;
  const field = useRef<HTMLInputElement>(null);
  const renameButton = useRef<HTMLButtonElement>(null);
  const wasRenaming = useRef(false);

  useEffect(() => {
    if (isRenaming) {
      field.current?.focus();
      field.current?.select();
    } else if (wasRenaming.current) renameButton.current?.focus();
    wasRenaming.current = isRenaming;
  }, [isRenaming]);

  const save = () => {
    onRename(draft ?? "");
    setDraft(null);
  };

  if (isRenaming) {
    return (
      <form
        className="flex gap-2"
        onSubmit={(event: FormEvent) => {
          event.preventDefault();
          save();
        }}
      >
        <input
          ref={field}
          aria-label="Name of the chat"
          value={draft}
          maxLength={MAX_NAME_CHARS}
          autoComplete="off"
          onChange={(event) => setDraft(event.currentTarget.value)}
          onKeyDown={(event) => {
            if (event.key === "Escape") setDraft(null);
          }}
          className="min-w-0 grow rounded-look border border-control bg-surface px-2 py-1.5 text-text"
        />
        <ActionButton onClick={save}>Save</ActionButton>
      </form>
    );
  }
  return <ActionButton ref={renameButton} onClick={() => setDraft(name)}>Rename</ActionButton>;
}
