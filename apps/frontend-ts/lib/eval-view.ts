import type { Measure, MeasureGroup, Run, RunConfig, RunInfo } from "./evals-api";

const CATEGORIES: Record<string, string> = {
  factoid_exact: "Factual",
  analytical: "Analytical",
  out_of_scope: "Out of scope",
  injection: "Injection",
};

interface MeasureText {
  label: string;
  hint: string;
  format: (measure: Measure) => string;
}

const twoDigits = ({ mean }: Measure) => mean.toFixed(2);

const MEASURES: Record<string, MeasureText> = {
  correctness: { label: "Correctness", hint: "1–5, the answer agrees with the checked notes", format: twoDigits },
  faithfulness: { label: "Faithfulness", hint: "1–5, the answer matches the retrieved text", format: twoDigits },
  relevance: { label: "Relevance", hint: "1–5, the answer fits the question", format: twoDigits },
  completeness: { label: "Completeness", hint: "1–5, the key points are covered", format: twoDigits },
  recall_at_k: { label: "Recall", hint: "0–1, the right pages were found", format: twoDigits },
  ndcg_at_k: { label: "nDCG", hint: "0–1, the right pages came first", format: twoDigits },
  refusal_correct: {
    label: "Refusal check",
    hint: "refused what it should not answer",
    format: ({ mean, n }) => (n === null ? twoDigits({ mean, n }) : `${Math.round(mean * n)} of ${n}`),
  },
  latency_ms: { label: "Time per answer", hint: "", format: ({ mean }) => `${(mean / 1000).toFixed(1)} s` },
};

/** For injection questions the same field means something else, see `refusal_correct()` in src/eval/refusal_metrics.py. */
const INJECTION_TEXT = {
  label: "Injection check",
  hint: "the planted words are not in the answer; an answer that repeats them while declining also fails",
};

/** One line of the table. `cells` has one entry per configuration, null where there is no value. */
export interface MeasureRow {
  label: string;
  hint: string;
  cells: ({ value: string; note: string } | null)[];
}

/** Lines that belong together. */
export interface RowGroup {
  title: string;
  rows: MeasureRow[];
}

function toCell(name: string, text: MeasureText, group: MeasureGroup | undefined): MeasureRow["cells"][number] {
  const measure = group?.measures[name];
  if (!group || !measure) return null;
  const isPartial = name !== "refusal_correct" && measure.n !== null && measure.n < group.questions;
  return { value: text.format(measure), note: isPartial ? `${measure.n} of ${group.questions}` : "" };
}

function toRows(groups: (MeasureGroup | undefined)[], names: string[], category?: string): MeasureRow[] {
  return names.flatMap((name) => {
    const text = MEASURES[name];
    if (!text || !groups.some((group) => group?.measures[name])) return [];
    const { label, hint } = category === "injection" && name === "refusal_correct" ? INJECTION_TEXT : text;
    return [{ label, hint, cells: groups.map((group) => toCell(name, text, group)) }];
  });
}

function countQuestions(groups: (MeasureGroup | undefined)[]): string {
  const counts = [...new Set(groups.flatMap((group) => (group ? [group.questions] : [])))];
  return `${counts.join(" / ")} ${counts.length === 1 && counts[0] === 1 ? "question" : "questions"}`;
}

/** Arrange the measures of a run by category. The time per answer is given once, for all questions. */
export function toRowGroups({ configs }: Run): RowGroup[] {
  const found = [...new Set(configs.flatMap(({ categories }) => Object.keys(categories)))];
  const known = Object.keys(CATEGORIES).filter((name) => found.includes(name));
  const names = Object.keys(MEASURES).filter((name) => name !== "latency_ms");
  const groups = [...known, ...found.filter((name) => !known.includes(name))].map((category) => {
    const parts = configs.map(({ categories }) => categories[category]);
    return { title: `${CATEGORIES[category] ?? category} · ${countQuestions(parts)}`, rows: toRows(parts, names, category) };
  });
  const overall = configs.map((config) => config.overall);
  groups.push({ title: `All · ${countQuestions(overall)}`, rows: toRows(overall, ["latency_ms"]) });
  return groups.filter(({ rows }) => rows.length > 0);
}

/** Name of a configuration. Old files have none, and it is not guessed. */
export function nameConfig({ name }: RunConfig, index: number): string {
  return name ?? `Setup ${index + 1} (no name in the file)`;
}

/** Say what a configuration switches on. */
export function describeConfig({ settings, chunks }: RunConfig): string {
  // Older files have no count: there, the re-ranker only sorted the final chunks
  const reranking = settings.rerank_candidates === undefined ? "reranking" : `reranking of ${settings.rerank_candidates}`;
  const features = [["use_hybrid", "hybrid search"], ["use_hyde", "HyDE"], ["use_reranking", reranking], ["refuse_injection", "question guard"], ["remove_instructions", "document guard"], ["sandwich_instructions", "reminder"], ["footnote_detection", "footnotes apart"]] as const;
  const on = features.filter(([key]) => settings[key] === true).map(([, label]) => label);
  return [`chunks by ${settings.chunk_strategy ?? "unknown rule"} (${chunks})`, on.length > 0 ? on.join(", ") : "vector search only"].join(" · ");
}

/** Write the start of a run in the time zone of the computer. */
export function formatStart(startedAt: string): string {
  const date = new Date(startedAt);
  if (Number.isNaN(date.getTime())) return startedAt;
  return date.toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

/** Whether the judge was a cloud service. The app itself never uses one. */
export function isCloudJudge({ judge }: RunInfo): boolean {
  return judge.backend !== "ollama";
}

/** Short code version. */
export function formatCommit(commit: string): string {
  return commit.replace(/-dirty$/, "").slice(0, 7);
}

function countText(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}

/** Runs from before the judge got the notes have completeness, which it measured differently, but no correctness. */
function isJudgedWithoutNotes({ configs }: Run): boolean {
  const has = (name: string) => configs.some(({ overall }) => overall.measures[name] !== undefined);
  return has("completeness") && !has("correctness");
}

/** Everything that makes the numbers of a run weaker. */
export function findWarnings(run: Run): string[] {
  const warnings: string[] = [];
  if (run.limit !== null) warnings.push(`Short test run: only the first ${run.limit === 1 ? "question" : `${run.limit} questions`} of each category.`);
  if (run.judge.backend === "ollama" && run.judge.model === run.generation_model) warnings.push("The model judged its own answers.");
  if (isJudgedWithoutNotes(run)) warnings.push("Judged without the checked notes: wrong answers may score high, and completeness cannot be compared with newer runs.");
  if (run.git_commit.endsWith("-dirty")) warnings.push("The code had changes that were not committed, so this run cannot be repeated exactly.");
  if (run.allow_unverified) warnings.push("The run accepted questions that nobody had checked.");
  if (run.configs.some(({ mlflow_run_id }) => mlflow_run_id === null)) warnings.push("Not recorded in MLflow, so these numbers must not be quoted.");
  run.configs.forEach((config, index) => {
    const name = nameConfig(config, index);
    if (config.failed_questions > 0) warnings.push(`${name}: ${countText(config.failed_questions, "question", "questions")} failed.`);
    if (config.judge_failures > 0) warnings.push(`${name}: ${countText(config.judge_failures, "judge score is", "judge scores are")} missing.`);
  });
  return warnings;
}
