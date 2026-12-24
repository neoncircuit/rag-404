import { afterEach, describe, expect, it, vi } from "vitest";
import { addDocument, deleteDocument, listDocuments, previewDocument } from "../lib/documents-api";
import { STORED } from "./fake-server";

const FILE = new File(["text"], "a.txt");
const reply = (response: () => Response | Promise<Response>) => {
  const fetch = vi.fn((_url: string, _init?: RequestInit) => Promise.resolve(response()));
  vi.stubGlobal("fetch", fetch);
  return fetch;
};
const code = (result: { ok: true } | { ok: false; error: { code: string } }) => (result.ok ? "ok" : result.error.code);

afterEach(() => vi.unstubAllGlobals());

describe("documents requests", () => {
  it.each(["Grüße.txt", "判決書.pdf", "100% #1?&.md", 'a"b\'.txt'])("sends %s unchanged, and not in the address", async (name) => {
    const fetch = reply(() => Response.json({ filename: name, chunks_created: 2, seconds: 0.1 }));
    const file = new File(["text"], name);
    expect(await addDocument(file, null)).toEqual({ ok: true, value: 2 });
    const [url, init] = fetch.mock.calls[0]!;
    const headers = new Headers(init?.headers); // Throws for characters a header cannot hold
    expect(decodeURIComponent(headers.get("X-Filename") ?? "")).toBe(name);
    expect(url).toBe("/api/documents");
    expect(init?.body).toBe(file);
  });

  it("fails without a request for a name that cannot be encoded", async () => {
    const fetch = reply(() => Response.json({}));
    const file = new File(["x"], "a.txt");
    Object.defineProperty(file, "name", { value: "\ud800.txt" }); // The constructor would replace it
    expect(code(await addDocument(file, null))).toBe("invalid_name");
    expect(fetch).not.toHaveBeenCalled();
  });

  it.each([
    ["no list", {}],
    ["null", null],
    ["a damaged entry", [STORED, { document_id: "x" }]],
    ["a text as count", [{ ...STORED, chunk_count: "4" }]],
  ])("never reads %s as an empty list", async (_name, body) => {
    reply(() => Response.json(body));
    expect(code(await listDocuments())).toBe("unusable_reply");
  });

  it("reads a list, also an empty one", async () => {
    reply(() => Response.json([STORED]));
    expect(await listDocuments()).toEqual({ ok: true, value: [STORED] });
    reply(() => Response.json([]));
    expect(await listDocuments()).toEqual({ ok: true, value: [] });
  });

  it.each([
    ["text that is no JSON", () => new Response("<html>"), "unusable_reply"],
    ["an error without JSON", () => new Response("bad gateway", { status: 502 }), "unknown"],
    ["an error with damaged JSON", () => Response.json({ error: "x" }, { status: 500 }), "unknown"],
    ["busy", () => Response.json({ error: { code: "busy", message: "x" } }, { status: 409 }), "busy"],
    ["a known error", () => Response.json({ error: { code: "extraction_failed", message: "No text." } }, { status: 422 }), "extraction_failed"],
    ["no connection", () => Promise.reject(new TypeError("offline")), "network"],
  ])("gives an error text for %s", async (_name, response, expected) => {
    for (const send of [listDocuments, () => addDocument(FILE, null), () => previewDocument(FILE)]) {
      reply(response);
      const result = await send();
      expect(code(result)).toBe(expected);
      expect(!result.ok && result.error.message.length).toBeGreaterThan(5);
    }
  });

  it("checks a preview", async () => {
    const good = { filename: "a.pdf", text: "t", characters: 1, pages: 1, quality: { status: "warning", message: "m" } };
    reply(() => Response.json(good));
    expect(await previewDocument(FILE)).toEqual({ ok: true, value: { text: "t", characters: 1, pages: 1, quality: good.quality } });
    for (const change of [{ text: 1 }, { characters: null }, { pages: "1" }, { quality: undefined }, { quality: { status: "bad", message: "m" } }]) {
      reply(() => Response.json({ ...good, ...change }));
      expect(code(await previewDocument(FILE))).toBe("unusable_reply");
    }
  });

  it("deletes by id, and a document that is already gone counts as deleted", async () => {
    const fetch = reply(() => new Response(null, { status: 204 }));
    expect(code(await deleteDocument("a/b", null))).toBe("ok");
    expect(fetch.mock.calls[0]?.[0]).toBe("/api/documents/a%2Fb");
    reply(() => Response.json({ error: { code: "not_found", message: "x" } }, { status: 404 }));
    expect(code(await deleteDocument("a", null))).toBe("ok");
  });
});
