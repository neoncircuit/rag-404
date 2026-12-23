import { nameConfig, toRowGroups } from "../lib/eval-view";
import type { Run } from "../lib/evals-api";

/** Properties of {@link ResultsTable}. */
export interface ResultsTableProps {
  run: Run;
}

/** Measures per category, one column per configuration. */
export function ResultsTable({ run }: ResultsTableProps) {
  return (
    <table className="w-full table-fixed border-collapse text-left">
      <caption className="sr-only">Measures by category and configuration</caption>
      <thead>
        <tr className="border-b border-control">
          <th scope="col" className="w-1/2 py-2 pr-3 font-medium">Measure</th>
          {run.configs.map((config, index) => (
            <th key={index} scope="col" className="py-2 pr-3 font-medium">{nameConfig(config, index)}</th>
          ))}
        </tr>
      </thead>
      {toRowGroups(run).map(({ title, rows }) => (
        <tbody key={title}>
          <tr>
            <th scope="rowgroup" colSpan={run.configs.length + 1} className="pt-5 pb-1 font-medium text-accent">{title}</th>
          </tr>
          {rows.map(({ label, hint, cells }) => (
            <tr key={label} className="border-b border-line align-top">
              <th scope="row" className="py-2 pr-3 font-normal">
                {label}
                {hint && <span className="block text-xs text-muted">{hint}</span>}
              </th>
              {cells.map((cell, index) => (
                <td key={index} className="py-2 pr-3 tabular-nums">
                  {cell ? (
                    <>
                      {cell.value}
                      {cell.note && <span className="block text-xs text-muted">from {cell.note}</span>}
                    </>
                  ) : (
                    <span aria-label="no value" role="img">–</span>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      ))}
    </table>
  );
}
