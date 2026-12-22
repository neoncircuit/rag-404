import type { Source } from "../lib/api-types";

/** Properties of {@link SourceList}. */
export interface SourceListProps {
  sources: Source[];
}

function describe({ filename, page, score, ocr_backend }: Source): string {
  const parts = [filename, page === null ? "" : `page ${page}`, `score ${score.toFixed(2)}`, ocr_backend ? "OCR" : ""];
  return parts.filter((part) => part !== "").join(" · ");
}

/** The document chunks behind an answer. Opening one shows its text. */
export function SourceList({ sources }: SourceListProps) {
  return (
    <section aria-label="Sources" className="space-y-1 border-t border-gray-200 pt-3 text-sm">
      <h3 className="font-medium">Sources</h3>
      {sources.map((source) => (
        <details key={source.index}>
          <summary className="cursor-pointer text-gray-700">[{source.index}] {describe(source)}</summary>
          <p className="mt-1 border-l-2 border-gray-300 pl-3 whitespace-pre-wrap text-gray-600">{source.snippet}</p>
        </details>
      ))}
    </section>
  );
}
