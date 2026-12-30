import { OVERVIEW_LABEL, type Source } from "../lib/api-types";

/** Properties of {@link SourceList}. */
export interface SourceListProps {
  sources: Source[];
}

function describe({ filename, page, score, ocr_backend, region }: Source): string {
  if (region === "overview") return `${filename} · ${OVERVIEW_LABEL}`;
  const parts = [filename, page === null ? "" : `page ${page}`, region ?? "", `score ${score.toFixed(2)}`, ocr_backend ? "OCR" : ""];
  return parts.filter((part) => part !== "").join(" · ");
}

/** The document chunks behind an answer. Opening one shows its text. */
export function SourceList({ sources }: SourceListProps) {
  return (
    <section aria-label="Sources" className="space-y-2 rounded-look border border-line bg-surface p-3 text-sm">
      <h3 className="font-medium">Sources</h3>
      {sources.map((source) => (
        <details key={source.index}>
          <summary className="cursor-pointer text-muted">
            <span className="text-accent">[{source.index}]</span> {describe(source)}
          </summary>
          {source.region === "overview" && <p className="mt-1 text-warn-text">Not a quote. Check it against the document.</p>}
          <p className="mt-1 border-l-2 border-line pl-3 whitespace-pre-wrap text-muted">{source.snippet}</p>
        </details>
      ))}
    </section>
  );
}
