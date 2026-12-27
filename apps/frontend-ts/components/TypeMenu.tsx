import { useRef, useState } from "react";
import { typeLabel, type StoredDocument } from "../lib/documents-api";
import { ActionButton } from "./ActionButton";

/** Properties of {@link TypeMenu}. */
export interface TypeMenuProps {
  document: StoredDocument;
  /** Types the server accepts. */
  types: string[];
  isBlocked: boolean;
  onSave: (type: string) => void;
}

/** Shows what kind of document this is, and lets the user correct it. */
export function TypeMenu({ document, types, isBlocked, onSave }: TypeMenuProps) {
  const [picked, setPicked] = useState<string | null>(null);
  const menu = useRef<HTMLSelectElement>(null);
  const { filename, document_type, document_type_by } = document;
  const chosen = picked ?? document_type;
  const options = types.includes(document_type) ? types : [document_type, ...types];
  return (
    <div className="flex w-full flex-wrap items-center gap-2">
      <select
        ref={menu}
        aria-label={`Type of ${filename}`}
        value={chosen}
        onChange={(event) => setPicked(event.currentTarget.value)}
        className="max-w-full rounded-look border border-control bg-surface px-2 py-1 text-text"
      >
        {options.map((type) => <option key={type} value={type}>{typeLabel(type)}</option>)}
      </select>
      {chosen !== document_type ? (
        <ActionButton
          label={`Save type of ${filename}`}
          isOff={isBlocked}
          onClick={() => {
            menu.current?.focus(); // The button goes away
            onSave(chosen);
          }}
        >
          Save type
        </ActionButton>
      ) : (
        document_type_by === "model" && document_type !== "unknown" && <span className="text-muted">Suggested by the model</span>
      )}
    </div>
  );
}
