/** Colour scheme ids, in the order shown in the header. */
export const SCHEMES = ["night", "case", "clinical", "terminal", "neon"] as const;

/** One of the five looks. */
export type Scheme = (typeof SCHEMES)[number];

/** Light/dark mode ids, in the order shown in the header. */
export const MODES = ["system", "light", "dark"] as const;

/** One of the three mode choices. */
export type Mode = (typeof MODES)[number];

/** User-facing names of the schemes. */
export const SCHEME_LABELS: Record<Scheme, string> = {
  night: "Night shift",
  case: "Case file",
  clinical: "Clinical",
  terminal: "Quiet terminal",
  neon: "Full neon",
};

/** User-facing names of the modes. */
export const MODE_LABELS: Record<Mode, string> = {
  system: "System",
  light: "Light",
  dark: "Dark",
};

/** Key of the only value the page keeps in localStorage. */
export const LOOK_STORAGE_KEY = "rag-404-look";

/** Saved look. */
export interface Look {
  scheme: Scheme;
  mode: Mode;
}

/** Look used when nothing valid is stored. */
export const DEFAULT_LOOK: Look = { scheme: "night", mode: "dark" };

/**
 * Check that a value is a known scheme id.
 *
 * @param value - Value read from storage or an event.
 * @returns Whether the value can be used as a scheme.
 */
export function isScheme(value: unknown): value is Scheme {
  return typeof value === "string" && (SCHEMES as readonly string[]).includes(value);
}

/**
 * Check that a value is a known mode id.
 *
 * @param value - Value read from storage or an event.
 * @returns Whether the value can be used as a mode.
 */
export function isMode(value: unknown): value is Mode {
  return typeof value === "string" && (MODES as readonly string[]).includes(value);
}

/**
 * Turn stored text into a look. Unknown or damaged values give the default.
 *
 * @param raw - Text read from localStorage, or null.
 * @returns A valid look, never throws.
 */
export function parseLook(raw: string | null): Look {
  if (raw === null) return { ...DEFAULT_LOOK };
  try {
    const value: unknown = JSON.parse(raw);
    if (typeof value !== "object" || value === null) return { ...DEFAULT_LOOK };
    const record = value as Record<string, unknown>;
    if (!isScheme(record.scheme) || !isMode(record.mode)) return { ...DEFAULT_LOOK };
    return { scheme: record.scheme, mode: record.mode };
  } catch {
    return { ...DEFAULT_LOOK };
  }
}

function browserStorage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

/**
 * Read the saved look. Blocked or missing storage gives the default.
 *
 * @param storage - Storage to read, or null to use the browser's.
 * @returns The saved look, falling back to the default.
 */
export function readLook(storage: Storage | null = browserStorage()): Look {
  if (!storage) return { ...DEFAULT_LOOK };
  try {
    return parseLook(storage.getItem(LOOK_STORAGE_KEY));
  } catch {
    return { ...DEFAULT_LOOK };
  }
}

/**
 * Save the look under the one storage key. Storage errors are ignored.
 *
 * @param look - Look to store.
 * @param storage - Storage to write, or null to use the browser's.
 */
export function saveLook(look: Look, storage: Storage | null = browserStorage()): void {
  if (!storage) return;
  try {
    storage.setItem(LOOK_STORAGE_KEY, JSON.stringify({ scheme: look.scheme, mode: look.mode }));
  } catch {
    // Blocked or full storage keeps the choice for this page only.
  }
}

/**
 * Apply a look to an element, normally `<html>`.
 *
 * @param element - Element whose data attributes drive the CSS.
 * @param look - Look to apply.
 */
export function applyLook(element: HTMLElement, look: Look): void {
  element.dataset.scheme = look.scheme;
  element.dataset.mode = look.mode;
}

/**
 * Inline script that applies the saved look before the page is drawn.
 *
 * The scheme and mode names are embedded from the lists above, so there is
 * one source of names. Storage access and parsing are guarded.
 *
 * @returns JavaScript source for a script element in `<head>`.
 */
export function lookInitScript(): string {
  const schemes = JSON.stringify(SCHEMES);
  const modes = JSON.stringify(MODES);
  const key = JSON.stringify(LOOK_STORAGE_KEY);
  const defaultScheme = JSON.stringify(DEFAULT_LOOK.scheme);
  const defaultMode = JSON.stringify(DEFAULT_LOOK.mode);
  return (
    `(function(){var d=document.documentElement;var s=${defaultScheme};var m=${defaultMode};` +
    `try{var raw=localStorage.getItem(${key});var v=raw?JSON.parse(raw):null;` +
    `var schemes=${schemes};var modes=${modes};` +
    `if(v&&schemes.indexOf(v.scheme)>=0&&modes.indexOf(v.mode)>=0){s=v.scheme;m=v.mode;}` +
    `}catch(e){}d.setAttribute("data-scheme",s);d.setAttribute("data-mode",m);})();`
  );
}

/** Script for `<head>`; built once so the HTML text is stable across renders. */
export const LOOK_INIT_SCRIPT = lookInitScript();
