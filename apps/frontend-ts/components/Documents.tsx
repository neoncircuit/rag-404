import { useRef } from "react";
import { formatTypes, type UploadLimits } from "../lib/chosen-files";
import type { SummaryTarget } from "../lib/chat-state";
import type { UseDocumentsResult } from "../lib/use-documents";
import type { UseJobResult } from "../lib/use-job";
import { ActionButton } from "./ActionButton";
import { ChosenFiles } from "./ChosenFiles";
import { Collections } from "./Collections";
import { StoredDocuments } from "./StoredDocuments";

/** Properties of {@link Documents}. */
export interface DocumentsProps {
  documents: UseDocumentsResult;
  limits: UploadLimits;
  /** Types a document can have. */
  types: string[];
  isAnswering: boolean;
  jobs: UseJobResult;
  /** Collection that the server has open, if known. */
  collection: string | null;
  onCollectionOpened: (name: string) => Promise<void>;
  onSummarise: (target: SummaryTarget) => void;
}

/** Part of the side panel for collections and their documents. */
export function Documents({ documents, limits, types, isAnswering, jobs, collection, onCollectionOpened, onSummarise }: DocumentsProps) {
  const field = useRef<HTMLInputElement>(null);
  const { list, files } = documents;
  const { isBlocked } = jobs;

  return (
    <section aria-label="Documents" className="space-y-4 py-4 text-sm wrap-anywhere">
      <h2 className="font-medium">Documents</h2>
      <Collections jobs={jobs} opened={collection} onOpened={onCollectionOpened} />
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <label className="relative cursor-pointer rounded-look border border-control bg-surface px-3 py-1.5 outline-offset-2 outline-accent hover:bg-page has-focus-visible:outline-3">
            Choose files
            <input
              ref={field}
              type="file"
              multiple
              accept={limits.upload_types.join(",")}
              aria-describedby="upload-limits"
              className="sr-only"
              onChange={(event) => {
                documents.choose([...(event.currentTarget.files ?? [])]);
                event.currentTarget.value = ""; // The same file can be chosen again
              }}
            />
          </label>
          <p id="upload-limits" className="text-muted">
            {formatTypes(limits.upload_types)}, up to {limits.upload_mb} MB each
          </p>
        </div>
        {files.length > 0 && (
          <>
            <ChosenFiles
              files={files}
              isBlocked={isBlocked}
              onPreview={documents.preview}
              onHidePreview={documents.hidePreview}
              onTryAgain={documents.tryAgain}
              onTakeOff={(id) => {
                field.current?.focus(); // The line goes away
                documents.takeOff(id);
              }}
            />
            <ActionButton look="main" isOff={isBlocked || !files.some(({ state }) => state.name === "ready")} onClick={documents.addAll}>
              Add
            </ActionButton>
          </>
        )}
      </div>
      {isAnswering && <p className="text-muted">Documents can be changed when the answer is finished.</p>}
      {documents.notice && <p role="alert" className="text-error">{documents.notice}</p>}
      <StoredDocuments
        list={list}
        types={types}
        isBlocked={isBlocked}
        onDelete={documents.remove}
        onSummarise={onSummarise}
        onTypeChange={documents.setType}
        onReload={() => void documents.reload()}
      />
    </section>
  );
}
