import { useRef } from "react";
import { describeConfig, findWarnings, formatCommit, formatStart, isCloudJudge, nameConfig } from "../lib/eval-view";
import type { Run } from "../lib/evals-api";
import { useEvals } from "../lib/use-evals";
import { ActionButton } from "./ActionButton";
import { ResultsTable } from "./ResultsTable";

const COMMAND = "python scripts/run_eval.py --domain legal --configs basic,full";

function RunDetails({ run }: { run: Run }) {
  const warnings = findWarnings(run);
  const facts = [
    ["Answers by", run.generation_model],
    ["Judged by", `${run.judge.model}${isCloudJudge(run) ? " (cloud service, used for this evaluation only)" : ""}`],
    ["Code version", formatCommit(run.git_commit)],
  ];
  return (
    <>
      <dl className="flex flex-wrap gap-x-6 gap-y-1">
        {facts.map(([term, value]) => (
          <div key={term} className="flex flex-wrap gap-x-2"><dt className="text-muted">{term}</dt><dd>{value}</dd></div>
        ))}
      </dl>
      {warnings.length > 0 && (
        <div role="note" className="rounded-look border-l-4 border-warn bg-warn-bg px-3 py-2 text-warn-text">
          <strong>Read these numbers with care</strong>
          <ul className="list-disc pl-5">{warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>
        </div>
      )}
      <ResultsTable run={run} />
      <ul aria-label="Configurations" className="space-y-1">
        {run.configs.map((config, index) => (
          <li key={index}><strong>{nameConfig(config, index)}</strong> <span className="text-muted">{describeConfig(config)}</span></li>
        ))}
      </ul>
      <p className="text-muted">
        The judge sees only the text that was retrieved, not the whole document. A high score means that the answer fits this text; it does not prove that the answer is right.
      </p>
    </>
  );
}

/** Results of the evaluation runs. Every number comes from a results file. */
export function Results() {
  const { list, run, error, choose, chosen, retry } = useEvals();
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <section aria-label="Evaluation results" className="grow space-y-5 py-6 text-sm wrap-anywhere">
      <h2 ref={heading} tabIndex={-1} className="text-lg font-medium">Evaluation results</h2>
      {error && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 text-error">
          <p>The results could not be read. {error}</p>
          <ActionButton
            onClick={() => {
              heading.current?.focus(); // The button goes away when the results arrive
              retry();
            }}
          >
            Try again
          </ActionButton>
        </div>
      )}
      {!error && !list && <p role="status" className="text-muted">Reading the results…</p>}
      {list && list.unreadable.length > 0 && <p role="note" className="text-muted">Files that cannot be read: {list.unreadable.join(", ")}</p>}
      {list && list.runs.length === 0 && (
        <div className="space-y-2">
          <p>No results yet. Run an evaluation inside <code>apps/backend-py/</code>, then open this view again:</p>
          <pre className="rounded-look border border-line bg-surface p-3 whitespace-pre-wrap"><code>{COMMAND}</code></pre>
        </div>
      )}
      {list && list.runs.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="run" className="font-medium">Run</label>
          <select
            id="run"
            value={chosen ?? ""}
            onChange={(event) => choose(event.currentTarget.value)}
            className="max-w-full rounded-look border border-control bg-surface px-2 py-1.5 text-text"
          >
            {list.runs.map((info) => (
              <option key={info.name} value={info.name}>
                {formatStart(info.started_at)} · {info.domain}{info.limit === null ? "" : " · short test"}
              </option>
            ))}
          </select>
        </div>
      )}
      {run && <RunDetails run={run} />}
    </section>
  );
}
