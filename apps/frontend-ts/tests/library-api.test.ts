import { afterEach, expect, it, vi } from "vitest";
import { createCollection, deleteCollection, listCollections, listModels, openCollection, switchModel } from "../lib/library-api";

const LIST = { current: "default", collections: ["default", "a b"] };
function answer(reply: () => Response) {
  const fetch = vi.fn(async (_url: string, _init?: RequestInit) => reply());
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
afterEach(() => vi.unstubAllGlobals());

it("sends each change as the contract says", async () => {
  const fetch = answer(() => Response.json(LIST));
  await createCollection("work");
  await openCollection("work");
  await switchModel("llama3.2:3b");
  await deleteCollection("a/b");
  expect(fetch.mock.calls.map(([url, init]) => [init?.method, url, init?.body])).toEqual([
    ["POST", "/api/collections", '{"name":"work"}'],
    ["PUT", "/api/collections/current", '{"name":"work"}'],
    ["PUT", "/api/models/current", '{"name":"llama3.2:3b"}'],
    ["DELETE", "/api/collections/a%2Fb", undefined],
  ]);
});

it("keeps the reason of a conflict, and explains busy", async () => {
  const fail = (code: string) => () => Response.json({ error: { code, message: "Reason." } }, { status: 409 });
  answer(fail("exists"));
  expect(await createCollection("work")).toEqual({ ok: false, error: { code: "exists", message: "Reason." } });
  answer(fail("busy"));
  expect(await createCollection("work")).toMatchObject({ error: { code: "busy", message: "The app is busy. Try again in a moment." } });
});

it.each([
  ["collections", listCollections, [{}, { current: 1, collections: [] }, { current: "a", collections: [1] }]],
  ["models", listModels, [{}, { current: "a" }, { current: "a", models: [{ name: "a" }] }, { current: "a", models: [{ name: "a", size_gb: 1 }] }, { current: "a", models: [null] }]],
])("rejects a list of %s that is not what the contract says", async (_name, read, bodies) => {
  for (const body of bodies) {
    answer(() => Response.json(body));
    expect(await read(), JSON.stringify(body)).toMatchObject({ ok: false, error: { code: "unusable_reply" } });
  }
});
