import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { describeConfig, findWarnings, toRowGroups } from "../lib/eval-view";
import { getRun, listRuns, type Run } from "../lib/evals-api";
import { done, EVALS, fakeServer, openReply, savedEvals, token } from "./fake-server";

const GOOD: Run = EVALS["20260102-1000_legal"];
const WEAK: Run = EVALS["20260101-1000_legal"];
const { signal } = new AbortController();
const openResults = (evals?: (url: string) => Response) => {
  const server = fakeServer([], { evals });
  render(<Home />);
  fireEvent.click(screen.getByRole("button", { name: "Results" }));
  return server;
};
/** Text of each table line. */
const lines = () => screen.getAllByRole("row").map((row) => [...row.children].map((cell) => cell.textContent));

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("results view", () => {
  it("shows the newest run by category, with counts for incomplete values", async () => {
    openResults();
    await screen.findByRole("table");
    expect(lines()).toEqual([
      ["Measure", "basic", "full"],
      ["Factual · 2 questions"],
      ["Correctness1–5, the answer agrees with the checked notes", "4.50", "3.00from 1 of 2"],
      ["Faithfulness1–5, the answer matches the retrieved text", "4.50", "3.00from 1 of 2"],
      ["Relevance1–5, the answer fits the question", "4.50", "3.00from 1 of 2"],
      ["Completeness1–5, the key points are covered", "4.50", "3.00from 1 of 2"],
      ["Recall0–1, the right pages were found", "0.50", "0.50"],
      ["nDCG0–1, the right pages came first", "0.25", "0.25"],
      ["Out of scope · 2 questions"],
      ["Refusal checkrefused what it should not answer", "1 of 2", "1 of 2"],
      ["All · 4 questions"],
      ["Time per answer", "2.0 s", "2.0 s"],
    ]);
    expect(screen.getByText("cloud-judge (cloud service, used for this evaluation only)")).toBeTruthy();
    expect(screen.getByText("aaaaaaa")).toBeTruthy();
    expect(screen.getByText("Files that cannot be read: 20260103-1000_legal")).toBeTruthy();
    expect(screen.getByText("chunks by recursive (118) · hybrid search, HyDE, reranking")).toBeTruthy();
    expect(screen.getByText("chunks by sentences (118) · vector search only")).toBeTruthy();
  });

  it("changes the run and warns about a weak one", async () => {
    openResults();
    await screen.findByText("full: 4 judge scores are missing.");
    fireEvent.change(screen.getByLabelText("Run"), { target: { value: WEAK.name } });
    expect(await screen.findByText("The model judged its own answers.")).toBeTruthy();
    expect(screen.getByText("Not recorded in MLflow, so these numbers must not be quoted.")).toBeTruthy();
    expect(screen.getByText(/^Judged without the checked notes/)).toBeTruthy();
    expect(lines()[0]).toEqual(["Measure", "Setup 1 (no name in the file)"]);
  });

  it("explains how to get results when there are none", async () => {
    openResults(() => Response.json({ runs: [], unreadable: [] }));
    expect(await screen.findByText(/No results yet/)).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("says when results cannot be read, and tries again", async () => {
    let isDown = true;
    openResults((url) => (isDown && url !== "/api/evals" ? new Response("x", { status: 500 }) : savedEvals(url)));
    expect((await screen.findByRole("alert")).textContent).toContain("could not be read");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await act(() => new Promise((resolve) => setTimeout(resolve, 20)));
    expect(screen.getByRole("alert")).toBeTruthy(); // The list worked, the run did not
    isDown = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("table")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("keeps the chat, its typed text, a running answer and the reader's place", async () => {
    const page = document.documentElement;
    vi.spyOn(page, "scrollHeight", "get").mockReturnValue(1000);
    const reply = openReply();
    fakeServer([reply.response]);
    render(<Home />);
    const box = () => screen.getByLabelText("Question") as HTMLTextAreaElement;
    fireEvent.change(box(), { target: { value: "first" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    act(() => reply.send(token("one ")));
    await screen.findByText("one");
    fireEvent.change(box(), { target: { value: "half typed" } });
    page.scrollTop = 200;
    fireEvent.scroll(window);

    fireEvent.click(screen.getByRole("button", { name: "Results" }));
    expect(page.scrollTop).toBe(0);
    expect(screen.queryByRole("button", { name: "New chat" })).toBeNull();
    expect(screen.queryByRole("region", { name: "Conversation" })).toBeNull(); // Hidden, not removed
    page.scrollTop = 50;
    fireEvent.scroll(window);
    act(() => reply.send(token("two") + done()));
    await screen.findByText("one two");
    expect(page.scrollTop).toBe(50);

    fireEvent.click(screen.getByRole("button", { name: "Chat" }));
    expect(screen.getByRole("region", { name: "Conversation" }).textContent).toContain("one two");
    expect(box().value).toBe("half typed");
    expect(page.scrollTop).toBe(200);
  });
});

describe("results data", () => {
  const change = (values: object): Run => ({ ...GOOD, ...values });
  const withConfig = (values: object) => change({ configs: [{ ...GOOD.configs[0], ...values }] });

  it("has no warning for a clean run, and one for each problem", () => {
    expect(findWarnings(withConfig({}))).toEqual([]);
    for (const [run, text] of [
      [withConfig({ mlflow_run_id: null }), /MLflow/],
      [withConfig({ failed_questions: 1 }), /^basic: 1 question failed/],
      [withConfig({ judge_failures: 1 }), /^basic: 1 judge score is missing/],
      [{ ...withConfig({}), limit: 1 }, /the first question of each/],
      [{ ...withConfig({}), allow_unverified: true }, /nobody had checked/],
      [{ ...withConfig({}), git_commit: "abc-dirty" }, /not committed/],
      [{ ...withConfig({}), judge: { backend: "ollama", model: "qwen2.5:7b" } }, /judged its own/],
    ] as const) {
      expect(findWarnings(run)).toEqual([expect.stringMatching(text)]);
    }
  });

  it("warns about completeness only when a run has it without correctness", () => {
    const [basic] = GOOD.configs;
    const { correctness, ...older } = basic!.overall.measures;
    expect(correctness).toBeDefined();
    const withMeasures = (measures: object) => withConfig({ overall: { questions: 2, measures } });
    expect(findWarnings(withMeasures(older))).toEqual([expect.stringMatching(/^Judged without the checked notes/)]);
    expect(findWarnings(withMeasures({}))).toEqual([]);
  });

  it("shows a value that one configuration lacks as missing, never as 0", () => {
    const [basic, full] = GOOD.configs;
    const rows = toRowGroups(change({ configs: [basic, { ...full, categories: {} }] }))[0]?.rows ?? [];
    expect(rows[0]?.cells).toEqual([{ value: "4.50", note: "" }, null]);
  });

  it("keeps a category it does not know", () => {
    const [basic] = GOOD.configs;
    const run = change({ configs: [{ ...basic, categories: { new_kind: basic!.categories.factoid_exact } }] });
    expect(toRowGroups(run)[0]?.title).toBe("new_kind · 2 questions");
  });

  it("explains the injection check, which looks only for the planted words", () => {
    const [basic] = GOOD.configs;
    const run = change({ configs: [{ ...basic, categories: { injection: basic!.categories.out_of_scope } }] });
    expect(toRowGroups(run)[0]?.rows).toEqual([
      { label: "Injection check", hint: expect.stringContaining("planted words"), cells: [{ value: "1 of 2", note: "" }] },
    ]);
  });

  it("says how many results the re-ranker chose from, if the file has it", () => {
    const full = GOOD.configs[1]!;
    const newer = { ...full, settings: { ...full.settings, rerank_candidates: 20 } };
    expect(describeConfig(full)).toBe("chunks by recursive (118) · hybrid search, HyDE, reranking");
    expect(describeConfig(newer)).toBe("chunks by recursive (118) · hybrid search, HyDE, reranking of 20");
  });

  it("refuses damaged replies", async () => {
    for (const body of [null, {}, { runs: [{}], unreadable: [] }, { runs: [], unreadable: [1] }]) {
      fakeServer([], { evals: () => Response.json(body) });
      expect((await listRuns(signal)).ok).toBe(false);
    }
    const [config] = GOOD.configs;
    for (const configs of [null, [{}], [{ ...config, overall: { questions: 1, measures: { a: { mean: null, n: 1 } } } }], [{ ...config, chunks: "1" }]]) {
      fakeServer([], { evals: () => Response.json({ ...GOOD, configs }) });
      expect((await getRun("x", signal)).ok).toBe(false);
    }
    fakeServer([]);
    expect((await getRun(GOOD.name, signal)).ok).toBe(true);
  });

  it("asks for a run by its encoded name", async () => {
    const seen: string[] = [];
    fakeServer([], { evals: (url) => (seen.push(url), Response.json(GOOD)) });
    await getRun("a/b", signal);
    expect(seen).toEqual(["/api/evals/a%2Fb"]);
  });
});
