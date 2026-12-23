import { afterEach, describe, expect, it } from "vitest";
import {
  applyLook,
  DEFAULT_LOOK,
  LOOK_INIT_SCRIPT,
  LOOK_STORAGE_KEY,
  MODES,
  parseLook,
  readLook,
  SCHEMES,
  saveLook,
} from "../lib/look";

const originalStorage = Object.getOwnPropertyDescriptor(window, "localStorage");

function resetDocument(): void {
  delete document.documentElement.dataset.scheme;
  delete document.documentElement.dataset.mode;
}

afterEach(() => {
  if (originalStorage) Object.defineProperty(window, "localStorage", originalStorage);
  localStorage.clear();
  resetDocument();
});

describe("look storage", () => {
  it("saves only the scheme and mode under one key and reads them back", () => {
    saveLook({ scheme: "case", mode: "light" });
    expect(localStorage.length).toBe(1);
    expect(localStorage.getItem(LOOK_STORAGE_KEY)).toBe('{"scheme":"case","mode":"light"}');
    expect(readLook()).toEqual({ scheme: "case", mode: "light" });
  });

  it.each([
    ["damaged JSON", "{not json"],
    ["unknown scheme", JSON.stringify({ scheme: "neon-ish", mode: "light" })],
    ["unknown mode", JSON.stringify({ scheme: "case", mode: "auto" })],
    ["missing mode", JSON.stringify({ scheme: "case" })],
    ["not an object", JSON.stringify(["case", "light"])],
    ["null", "null"],
  ])("gives the default for %s", (_name, raw) => {
    expect(parseLook(raw)).toEqual(DEFAULT_LOOK);
    localStorage.setItem(LOOK_STORAGE_KEY, raw);
    expect(readLook()).toEqual(DEFAULT_LOOK);
  });

  it("gives the default when storage is blocked or throws", () => {
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      get() {
        throw new Error("blocked");
      },
    });
    expect(readLook()).toEqual(DEFAULT_LOOK);
    expect(() => saveLook({ scheme: "case", mode: "light" })).not.toThrow();

    const broken = {
      getItem() {
        throw new Error("blocked");
      },
      setItem() {
        throw new Error("blocked");
      },
    } as unknown as Storage;
    expect(readLook(broken)).toEqual(DEFAULT_LOOK);
    expect(() => saveLook({ scheme: "case", mode: "light" }, broken)).not.toThrow();
  });

  it("applies a look to the element", () => {
    applyLook(document.documentElement, { scheme: "terminal", mode: "system" });
    expect(document.documentElement.dataset.scheme).toBe("terminal");
    expect(document.documentElement.dataset.mode).toBe("system");
  });
});

describe("look script", () => {
  it("embeds the scheme and mode lists", () => {
    for (const scheme of SCHEMES) expect(LOOK_INIT_SCRIPT).toContain(JSON.stringify(scheme));
    for (const mode of MODES) expect(LOOK_INIT_SCRIPT).toContain(JSON.stringify(mode));
    expect(LOOK_INIT_SCRIPT).toContain(JSON.stringify(LOOK_STORAGE_KEY));
  });

  it("applies a saved valid look before the page is drawn", () => {
    localStorage.setItem(LOOK_STORAGE_KEY, JSON.stringify({ scheme: "clinical", mode: "system" }));
    window.eval(LOOK_INIT_SCRIPT);
    expect(document.documentElement.dataset.scheme).toBe("clinical");
    expect(document.documentElement.dataset.mode).toBe("system");
  });

  it.each([
    ["damaged JSON", "{oops"],
    ["unknown values", JSON.stringify({ scheme: "other", mode: "other" })],
  ])("leaves the default in place for %s", (_name, raw) => {
    localStorage.setItem(LOOK_STORAGE_KEY, raw);
    window.eval(LOOK_INIT_SCRIPT);
    expect(document.documentElement.dataset.scheme).toBe(DEFAULT_LOOK.scheme);
    expect(document.documentElement.dataset.mode).toBe(DEFAULT_LOOK.mode);
  });

  it("uses the default when storage access throws", () => {
    Object.defineProperty(window, "localStorage", {
      configurable: true,
      get() {
        throw new Error("blocked");
      },
    });
    expect(() => window.eval(LOOK_INIT_SCRIPT)).not.toThrow();
    expect(document.documentElement.dataset.scheme).toBe(DEFAULT_LOOK.scheme);
    expect(document.documentElement.dataset.mode).toBe(DEFAULT_LOOK.mode);
  });
});
