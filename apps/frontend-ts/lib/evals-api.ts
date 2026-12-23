import { isRecord } from "./api";
import { type ApiResult, FAILED_CONNECTION, isCount, request } from "./request";

/** What is known about a run without its measures. */
export interface RunInfo {
  name: string;
  domain: string;
  started_at: string;
  git_commit: string;
  generation_model: string;
  judge: { backend: string; model: string };
  /** Questions per category of a short test run, null for a full one. */
  limit: number | null;
  allow_unverified: boolean;
}

/** All runs, newest first, and the names of files that cannot be read. */
export interface RunList {
  runs: RunInfo[];
  unreadable: string[];
}

/** Mean of one measure. `n` is the number of questions it is based on, null when the file does not say. */
export interface Measure {
  mean: number;
  n: number | null;
}

/** Measures of all questions or of one category. One without a value is left out. */
export interface MeasureGroup {
  questions: number;
  measures: Record<string, Measure>;
}

/** One configuration of a run. */
export interface RunConfig {
  /** Null in files from before names were saved. */
  name: string | null;
  settings: Record<string, string | number | boolean>;
  chunks: number;
  mlflow_run_id: string | null;
  judge_failures: number;
  failed_questions: number;
  overall: MeasureGroup;
  categories: Record<string, MeasureGroup>;
}

/** A run with its measures. */
export interface Run extends RunInfo {
  configs: RunConfig[];
}

function readInfo(value: unknown): RunInfo | null {
  if (!isRecord(value) || !isRecord(value.judge)) return null;
  const { name, domain, started_at, git_commit, generation_model, limit, allow_unverified } = value;
  const { backend, model } = value.judge;
  if (typeof name !== "string" || typeof domain !== "string" || typeof started_at !== "string") return null;
  if (typeof git_commit !== "string" || typeof generation_model !== "string") return null;
  if (typeof backend !== "string" || typeof model !== "string" || typeof allow_unverified !== "boolean") return null;
  if (limit !== null && !isCount(limit)) return null;
  return { name, domain, started_at, git_commit, generation_model, judge: { backend, model }, limit, allow_unverified };
}

/** Read every value with `read`. One that cannot be used makes the whole result null. */
function readAll<T>(values: unknown[], read: (value: unknown) => T | null): T[] | null {
  const results: T[] = [];
  for (const value of values) {
    const result = read(value);
    if (result === null) return null;
    results.push(result);
  }
  return results;
}

function readRecord<T>(value: unknown, read: (value: unknown) => T | null): Record<string, T> | null {
  if (!isRecord(value)) return null;
  const results = readAll(Object.values(value), read);
  return results && Object.fromEntries(Object.keys(value).map((key, index) => [key, results[index] as T]));
}

function readMeasure(value: unknown): Measure | null {
  if (!isRecord(value) || typeof value.mean !== "number") return null;
  if (value.n !== null && !isCount(value.n)) return null;
  return { mean: value.mean, n: value.n };
}

function readGroup(value: unknown): MeasureGroup | null {
  if (!isRecord(value) || !isCount(value.questions)) return null;
  const measures = readRecord(value.measures, readMeasure);
  return measures && { questions: value.questions, measures };
}

function readSetting(value: unknown): string | number | boolean | null {
  return typeof value === "string" || typeof value === "number" || typeof value === "boolean" ? value : null;
}

function readConfig(value: unknown): RunConfig | null {
  if (!isRecord(value)) return null;
  const { name, chunks, mlflow_run_id, judge_failures, failed_questions } = value;
  const settings = readRecord(value.settings, readSetting);
  const overall = readGroup(value.overall);
  const categories = readRecord(value.categories, readGroup);
  if (!settings || !overall || !categories) return null;
  if (name !== null && typeof name !== "string") return null;
  if (mlflow_run_id !== null && typeof mlflow_run_id !== "string") return null;
  if (!isCount(chunks) || !isCount(judge_failures) || !isCount(failed_questions)) return null;
  return { name, settings, chunks, mlflow_run_id, judge_failures, failed_questions, overall, categories };
}

function readList(body: unknown): RunList | null {
  if (!isRecord(body) || !Array.isArray(body.runs) || !Array.isArray(body.unreadable)) return null;
  const runs = readAll(body.runs, readInfo);
  const unreadable = readAll(body.unreadable, (name) => (typeof name === "string" ? name : null));
  return runs && unreadable && { runs, unreadable };
}

function readRun(body: unknown): Run | null {
  const info = readInfo(body);
  if (!info || !isRecord(body) || !Array.isArray(body.configs)) return null;
  const configs = readAll(body.configs, readConfig);
  return configs && { ...info, configs };
}

/** Read which evaluation runs there are. */
export function listRuns(signal: AbortSignal): Promise<ApiResult<RunList>> {
  return request("/api/evals", { signal }, readList, FAILED_CONNECTION);
}

/** Read one run. */
export function getRun(name: string, signal: AbortSignal): Promise<ApiResult<Run>> {
  return request(`/api/evals/${encodeURIComponent(name)}`, { signal }, readRun, FAILED_CONNECTION);
}
