import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { CopyAnswer } from "../components/CopyAnswer";
import type { Source } from "../lib/api-types";

const source = (index: number, page: number | null): Source => ({ index, filename: "case.pdf", page, score: 0.5, snippet: "secret snippet", ocr_backend: null, region: null });
const press = () => act(async () => void fireEvent.click(screen.getByRole("button")));

beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("copying an answer", () => {
  it("takes the sources along and says that it is done", async () => {
    const writeText = vi.fn(async () => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<CopyAnswer text={"**Dismissed** [1].\n\n- a * b"} sources={[source(1, 4), source(2, null)]} />);
    await press();
    expect(writeText).toHaveBeenCalledWith("Dismissed [1].\n\n- a * b\n\nSources:\n[1] case.pdf, page 4\n[2] case.pdf");
    expect(screen.getByRole("button").textContent).toBe("Copied");
    expect(screen.getByRole("status").textContent).toBe("The answer was copied.");
    act(() => void vi.advanceTimersByTime(3000));
    expect(screen.getByRole("button").textContent).toBe("Copy");
  });

  it("names the model at the end", async () => {
    const writeText = vi.fn(async () => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<CopyAnswer text="Yes [1]." sources={[source(1, 4)]} model="qwen2.5:7b" />);
    await press();
    expect(writeText).toHaveBeenCalledWith("Yes [1].\n\nSources:\n[1] case.pdf, page 4\n\nWritten by the AI model qwen2.5:7b");
  });

  it("says that an overview was written by the AI", async () => {
    const writeText = vi.fn(async () => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<CopyAnswer text="Lim [2]." sources={[source(1, 4), { ...source(2, null), region: "overview" }]} />);
    await press();
    expect(writeText).toHaveBeenCalledWith("Lim [2].\n\nSources:\n[1] case.pdf, page 4\n[2] case.pdf, overview written by the AI");
  });

  it("puts a safety warning first, and leaves out an empty list of sources", async () => {
    const writeText = vi.fn(async () => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<CopyAnswer text="Yes." sources={[]} warning="Safety warning." />);
    await press();
    expect(writeText).toHaveBeenCalledWith("Safety warning.\n\nYes.");
  });

  it.each([
    ["refused", { clipboard: { writeText: () => Promise.reject(new Error("no")) } }],
    ["missing", {}],
  ])("says when the clipboard is %s", async (_, navigator) => {
    vi.stubGlobal("navigator", navigator);
    render(<CopyAnswer text="Yes." sources={[]} />);
    await press();
    expect(screen.getByRole("button").textContent).toBe("Could not copy");
  });
});
