import { useEffect, useRef, useState } from "react";
import { formatChunks } from "../lib/chosen-files";
import type { StoredDocument } from "../lib/documents-api";
import type { DocumentList } from "../lib/use-documents";
import { ActionButton } from "./ActionButton";

/** Properties of {@link StoredDocuments}. */
export interface StoredDocumentsProps {
  list: DocumentList;
  /** Whether the server cannot take a job now. */
  isBlocked: boolean;
  onDelete: (document: StoredDocument) => void;
  onReload: () => void;
}

interface RowProps {
  document: StoredDocument;
  isBlocked: boolean;
  onDelete: () => void;
}

function Row({ document, isBlocked, onDelete }: RowProps) {
  const [isAsking, setIsAsking] = useState(false);
  const cancelButton = useRef<HTMLButtonElement>(null);
  const deleteButton = useRef<HTMLButtonElement>(null);
  const wasAsking = useRef(false);

  useEffect(() => {
    if (isAsking) cancelButton.current?.focus();
    else if (wasAsking.current) deleteButton.current?.focus();
    wasAsking.current = isAsking;
  }, [isAsking]);

  const { filename, file_type, chunk_count } = document;
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-2">
      {isAsking ? (
        <>
          <p className="min-w-0 flex-1 basis-48">
            Delete <strong>{filename}</strong>? Answers already shown stay until “New chat”.
          </p>
          <div className="flex gap-2">
            <ActionButton label={`Delete ${filename} now`} look="main" isOff={isBlocked} onClick={onDelete}>Delete</ActionButton>
            <ActionButton ref={cancelButton} onClick={() => setIsAsking(false)}>Cancel</ActionButton>
          </div>
        </>
      ) : (
        <>
          <p className="min-w-0 flex-1 basis-48">
            {filename} <span className="text-muted">· {file_type} · {formatChunks(chunk_count)}</span>
          </p>
          <ActionButton ref={deleteButton} label={`Delete ${filename}`} isOff={isBlocked} onClick={() => setIsAsking(true)}>Delete</ActionButton>
        </>
      )}
    </li>
  );
}

/** The documents that questions are answered from. */
export function StoredDocuments({ list, isBlocked, onDelete, onReload }: StoredDocumentsProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <div className="space-y-2">
      <h3 ref={heading} tabIndex={-1} className="font-medium">Stored documents</h3>
      {list.state === "loading" && <p className="text-muted">Reading the list…</p>}
      {list.state === "failed" && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 text-error">
          <p>The list of documents could not be read. {list.message}</p>
          <ActionButton
            onClick={() => {
              heading.current?.focus(); // The button goes away when the list arrives
              onReload();
            }}
          >
            Try again
          </ActionButton>
        </div>
      )}
      {list.state === "ready" && list.documents.length === 0 && <p className="text-muted">Nothing is stored yet.</p>}
      {list.state === "ready" && list.documents.length > 0 && (
        <ul aria-label="Stored documents" className="max-h-72 divide-y divide-line overflow-y-auto rounded-look border border-line bg-surface px-3">
          {list.documents.map((document) => (
            <Row
              key={document.document_id}
              document={document}
              isBlocked={isBlocked}
              onDelete={() => {
                heading.current?.focus(); // The line goes away
                onDelete(document);
              }}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
