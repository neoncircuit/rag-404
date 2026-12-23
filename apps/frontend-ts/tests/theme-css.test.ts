import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { SCHEMES, type Scheme } from "../lib/look";

const CSS = readFileSync("app/schemes.css", "utf-8");
const VARIABLES = [
  "accent",
  "control",
  "decor",
  "error",
  "line",
  "muted",
  "on-accent",
  "page",
  "surface",
  "text",
  "warn",
  "warn-bg",
  "warn-text",
];
const PAIRS: [string, string, number][] = [
  ["text", "page", 7],
  ["text", "surface", 7],
  ["warn-text", "warn-bg", 7],
  ["muted", "page", 4.5],
  ["muted", "surface", 4.5],
  ["accent", "page", 4.5],
  ["accent", "surface", 4.5],
  ["error", "page", 4.5],
  ["error", "surface", 4.5],
  ["on-accent", "accent", 4.5],
  ["control", "page", 3],
  ["control", "surface", 3],
];

type Colours = Record<string, { light: string; dark: string }>;

function parseSchemes(css: string): Record<string, Colours> {
  const found: Record<string, Colours> = {};
  for (const match of css.matchAll(/:root\[data-scheme="([^"]+)"\]\s*\{([^}]*)\}/g)) {
    const id = match[1];
    const body = match[2];
    if (id === undefined || body === undefined) continue;
    const values: Colours = {};
    for (const declaration of body.matchAll(/--([a-z-]+):\s*light-dark\(([^)]+)\);/g)) {
      const name = declaration[1];
      const pair = declaration[2];
      if (name === undefined || pair === undefined) continue;
      const colours = pair.split(",").map((part) => part.trim());
      if (colours.length === 2 && colours[0] !== undefined && colours[1] !== undefined) {
        values[name] = { light: colours[0], dark: colours[1] };
      }
    }
    found[id] = values;
  }
  return found;
}

function luminance(hex: string): number {
  const match = /^#([0-9a-f]{6})$/i.exec(hex.trim());
  if (!match?.[1]) throw new Error(`Not a six-digit hex colour: ${hex}`);
  const value = match[1];
  const channels = [0, 2, 4].map((start) => {
    const part = Number.parseInt(value.slice(start, start + 2), 16) / 255;
    return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * (channels[0] ?? 0) + 0.7152 * (channels[1] ?? 0) + 0.0722 * (channels[2] ?? 0);
}

function contrast(foreground: string, background: string): number {
  const a = luminance(foreground);
  const b = luminance(background);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

const schemes = parseSchemes(CSS);

describe("schemes.css", () => {
  it("has exactly the schemes in the list, each with all 13 variables", () => {
    expect(Object.keys(schemes).sort()).toEqual([...SCHEMES].sort());
    for (const scheme of SCHEMES) {
      expect(Object.keys(schemes[scheme] ?? {}).sort(), scheme).toEqual(VARIABLES);
    }
  });

  it("is the only source of scheme selectors", () => {
    const selectors = [...CSS.matchAll(/\[data-scheme="([^"]+)"\]/g)].map((match) => match[1]);
    expect(new Set(selectors)).toEqual(new Set(SCHEMES));
  });

  it.each(SCHEMES.flatMap((scheme) => PAIRS.map(([foreground, background, minimum]) => ({ scheme, foreground, background, minimum }))))(
    "$scheme: $foreground on $background in both modes",
    ({ scheme, foreground, background, minimum }: { scheme: Scheme; foreground: string; background: string; minimum: number }) => {
      const colours = schemes[scheme];
      expect(colours, scheme).toBeDefined();
      for (const mode of ["light", "dark"] as const) {
        const fg = colours?.[foreground]?.[mode];
        const bg = colours?.[background]?.[mode];
        expect(fg, `${scheme}/${mode} ${foreground}`).toBeDefined();
        expect(bg, `${scheme}/${mode} ${background}`).toBeDefined();
        const ratio = contrast(fg ?? "", bg ?? "");
        expect(ratio, `${scheme}/${mode}: ${foreground} (${fg}) on ${background} (${bg}) = ${ratio.toFixed(2)}`).toBeGreaterThanOrEqual(minimum);
      }
    },
  );
});
