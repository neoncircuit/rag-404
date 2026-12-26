import { describe, expect, it } from "vitest";
import { getSettings, getStatus } from "../lib/api";
import { SETTINGS } from "./fake-server";

describe("API readers", () => {
  it("reads status fields and returns null for unreadable replies", async () => {
    const original = globalThis.fetch;
    globalThis.fetch = async () => Response.json({ ready: true, busy: false, backend: "ollama", model: "qwen", llm_reachable: true, chunks: 3 });
    expect(await getStatus()).toEqual({ ready: true, busy: false, backend: "ollama", model: "qwen", llm_reachable: true, chunks: 3, collection: null, compare: false, ram: null, gpu: null });
    globalThis.fetch = async () => new Response("bad", { status: 200 });
    expect(await getStatus()).toBeNull();
    globalThis.fetch = original;
  });

  it("reads settings and rejects unknown domain options", async () => {
    const original = globalThis.fetch;
    globalThis.fetch = async () => Response.json({
      ...SETTINGS,
      domain: { default: "legal", options: ["default", "legal", "medical"] },
      limits: { question_chars: 1000, history_items: 20, history_item_chars: 20000, upload_mb: 50, upload_types: [".pdf"] },
    });
    expect(await getSettings()).toMatchObject({ domain: { default: "legal" }, limits: { question_chars: 1000 }, refuse_injection: null });
    for (const refuse_injection of [true, false, null]) {
      globalThis.fetch = async () => Response.json({ ...SETTINGS, refuse_injection });
      expect(await getSettings()).toMatchObject({ refuse_injection });
    }
    globalThis.fetch = async () => Response.json({
      ...SETTINGS,
      domain: { default: "legal", options: ["legal"] },
      limits: { question_chars: 1000, history_items: 20, history_item_chars: 20000, upload_mb: 50, upload_types: [1] },
    });
    expect(await getSettings()).toBeNull();
    globalThis.fetch = async () => Response.json({ ...SETTINGS, domain: { default: "other", options: ["other"] }, limits: {} });
    expect(await getSettings()).toBeNull();
    globalThis.fetch = async () => Response.json({ ...SETTINGS, n_results: { default: 5, min: 1 } });
    expect(await getSettings()).toBeNull();
    globalThis.fetch = original;
  });
});
