import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { DEFAULT_LOOK, LOOK_STORAGE_KEY } from "../lib/look";
import { done, fakeServer, token } from "./fake-server";

async function openPage() {
  const result = render(<Home />);
  await screen.findByText("qwen2.5:7b · 4 chunks");
  fireEvent.click(screen.getByRole("button", { name: "Settings" }));
  return result;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  localStorage.clear();
  delete document.documentElement.dataset.scheme;
  delete document.documentElement.dataset.mode;
});

describe("look on the page", () => {
  it("starts with the default look and applies and remembers a choice", async () => {
    fakeServer([]);
    const first = await openPage();
    expect(document.documentElement.dataset.scheme).toBe(DEFAULT_LOOK.scheme);
    expect(document.documentElement.dataset.mode).toBe(DEFAULT_LOOK.mode);
    expect((screen.getByLabelText("Colours") as HTMLSelectElement).value).toBe(DEFAULT_LOOK.scheme);
    expect((screen.getByLabelText("Mode") as HTMLSelectElement).value).toBe(DEFAULT_LOOK.mode);

    fireEvent.change(screen.getByLabelText("Colours"), { target: { value: "case" } });
    fireEvent.change(screen.getByLabelText("Mode"), { target: { value: "light" } });
    expect(document.documentElement.dataset.scheme).toBe("case");
    expect(document.documentElement.dataset.mode).toBe("light");
    expect(localStorage.getItem(LOOK_STORAGE_KEY)).toBe('{"scheme":"case","mode":"light"}');

    first.unmount();
    delete document.documentElement.dataset.scheme;
    delete document.documentElement.dataset.mode;
    await openPage();
    expect(document.documentElement.dataset.scheme).toBe("case");
    expect(document.documentElement.dataset.mode).toBe("light");
    expect((screen.getByLabelText("Colours") as HTMLSelectElement).value).toBe("case");
    expect((screen.getByLabelText("Mode") as HTMLSelectElement).value).toBe("light");
  });

  it.each([
    ["damaged storage", "{broken"],
    ["unknown values", JSON.stringify({ scheme: "unknown", mode: "unknown" })],
  ])("gives the default for %s", async (_name, raw) => {
    localStorage.setItem(LOOK_STORAGE_KEY, raw);
    fakeServer([]);
    await openPage();
    expect(document.documentElement.dataset.scheme).toBe(DEFAULT_LOOK.scheme);
    expect(document.documentElement.dataset.mode).toBe(DEFAULT_LOOK.mode);
  });

  it("never stores a question or an answer", async () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    fakeServer([token("secret answer") + done()]);
    await openPage();
    fireEvent.change(screen.getByLabelText("Question"), { target: { value: "secret question" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("secret answer")).toBeTruthy();
    expect(setItem).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText("Colours"), { target: { value: "neon" } });
    expect(setItem.mock.calls.map(([key]) => key)).toEqual([LOOK_STORAGE_KEY]);
    expect(localStorage.length).toBe(1);
    const stored = localStorage.getItem(LOOK_STORAGE_KEY) ?? "";
    expect(stored).not.toContain("secret");
    expect(JSON.parse(stored)).toEqual({ scheme: "neon", mode: "dark" });
  });
});
