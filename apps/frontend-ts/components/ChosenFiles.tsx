import { type ChosenFile, describeState, formatSize, type PreviewState } from "../lib/chosen-files";
import { ActionButton } from "./ActionButton";

/** Properties of {@link ChosenFiles}. */
export interface ChosenFilesProps {
  files: ChosenFile[];
  /** Whether the server cannot take a job now. */
  isBlocked: boolean;
  onPreview: (id: number) => void;
  onHidePreview: (id: number) => void;
  onTryAgain: (id: number) => void;
  onTakeOff: (id: number) => void;
}

const WARNING = "rounded-look border-l-4 border-warn bg-warn-bg px-3 py-2 text-warn-text";

function Preview({ name, state }: { name: string; state: PreviewState }) {
  if (state.name === "loading") return <p className="text-muted">Reading the text…</p>;
  if (state.name === "failed") return <p role="alert" className={WARNING}>{state.error.message}</p>;
  const { text, characters, pages, quality } = state.preview;
  const facts = [`${characters.toLocaleString("en")} characters`, pages === null ? "" : `${pages} ${pages === 1 ? "page" : "pages"}`];
  return (
    <div className="space-y-2">
      <p className="text-muted">{facts.filter((fact) => fact !== "").join(" · ")}</p>
      {quality && <p className={quality.status === "ok" ? "text-muted" : WARNING}>{quality.message}</p>}
      <div
        role="region"
        aria-label={`Start of ${name}`}
        tabIndex={0}
        className="max-h-60 overflow-y-auto rounded-look border border-line bg-page p-3 whitespace-pre-wrap"
      >
        {text}
        {characters > text.length && "…"}
      </div>
    </div>
  );
}

/** The files that were chosen, each with its state and what can be done with it. */
export function ChosenFiles({ files, isBlocked, onPreview, onHidePreview, onTryAgain, onTakeOff }: ChosenFilesProps) {
  return (
    <ul aria-label="Chosen files" className="space-y-2">
      {files.map(({ id, file, state, preview }) => {
        const isFailed = state.name === "failed" || state.name === "rejected";
        return (
          <li key={id} tabIndex={-1} className="space-y-2 rounded-look border border-line bg-surface p-3">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
              <div className="min-w-0 flex-1 basis-48">
                <p className="font-medium">{file.name}</p>
                <p className={isFailed ? "text-error" : "text-muted"}>{formatSize(file.size)} · {describeState(state)}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {state.name === "failed" && (
                  <ActionButton
                    label={`Try again: ${file.name}`}
                    isOff={isBlocked}
                    onClick={() => {
                      // This button goes away, so the focus stays on the file
                      (document.activeElement?.closest("li") as HTMLElement | null)?.focus();
                      onTryAgain(id);
                    }}
                  >
                    Try again
                  </ActionButton>
                )}
                {state.name !== "rejected" && (
                  <ActionButton
                    label={`${preview ? "Hide preview" : "Preview"} of ${file.name}`}
                    isExpanded={preview !== null}
                    isOff={preview ? preview.name === "loading" : isBlocked}
                    onClick={() => (preview ? onHidePreview(id) : onPreview(id))}
                  >
                    {preview ? "Hide preview" : "Preview"}
                  </ActionButton>
                )}
                <ActionButton label={`Take off the list: ${file.name}`} isOff={state.name === "adding"} onClick={() => onTakeOff(id)}>
                  Take off
                </ActionButton>
              </div>
            </div>
            {preview && <Preview name={file.name} state={preview} />}
          </li>
        );
      })}
    </ul>
  );
}
