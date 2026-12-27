import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { listDocuments } from "../lib/documents-api";
import { type Documents, fakeServer, SETTINGS, STORED } from "./fake-server";

const TYPES = ["study", "patient_record", "judgment", "unknown"];
const settings = () => Promise.resolve(Response.json({ ...SETTINGS, document_types: { options: TYPES, suggest: true } }));

/** Server with one document that keeps the type it is given. */
function typed(type: string, by: "model" | "user" | null, answer: () => Response | Promise<Response> | undefined = () => undefined) {
  const state = { document: { ...STORED, document_type: type, document_type_by: by }, sent: [] as { url: string; body: unknown; collection: string | null }[] };
  const documents: Documents = async (method, url, init) => {
    if (method !== "PUT") return Response.json([state.document]);
    const body = JSON.parse(String(init?.body));
    state.sent.push({ url, body, collection: new Headers(init?.headers).get("X-Collection") });
    const special = await answer();
    if (special) return special;
    state.document = { ...state.document, document_type: body.type, document_type_by: "user" };
    return Response.json({ document_type: body.type, document_type_by: "user" });
  };
  return { state, documents };
}

async function openPage(documents: Documents, withTypes = true) {
  fakeServer([], { documents, ...(withTypes ? { settings: settings() } : {}) });
  render(<Home />);
  fireEvent.click(await screen.findByRole("button", { name: "Documents (1)" }));
  await screen.findByRole("list", { name: "Stored documents" });
}
const menu = () => screen.findByRole<HTMLSelectElement>("combobox", { name: "Type of case.pdf" });
const pick = async (value: string) => fireEvent.change(await menu(), { target: { value } });
const save = () => screen.queryByRole("button", { name: "Save type of case.pdf" });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("document types", () => {
  it("shows a suggested type as such, and that it protects nothing", async () => {
    await openPage(typed("judgment", "model").documents);
    expect((await menu()).value).toBe("judgment");
    expect([...(await menu()).options].map(({ text }) => text)).toEqual(["Study", "Patient record", "Judgment", "Unknown"]);
    expect(screen.getByText("Suggested by the model")).toBeTruthy();
    expect(screen.getByText(/only a label.*does not restrict who can open/i)).toBeTruthy();
  });

  it.each([["unknown", "model"], ["judgment", "user"], ["unknown", null]] as const)("calls %s chosen by %s no suggestion", async (type, by) => {
    await openPage(typed(type, by).documents);
    await menu();
    expect(screen.queryByText("Suggested by the model")).toBeNull();
  });

  it("stores a correction only when it is saved", async () => {
    const { state, documents } = typed("judgment", "model");
    await openPage(documents);
    expect(await menu()).toBeTruthy();
    expect(save()).toBeNull();
    await pick("patient_record");
    expect(state.sent).toEqual([]);
    fireEvent.click(save()!);
    await waitFor(() => expect(save()).toBeNull());
    expect(state.sent).toEqual([{ url: "/api/documents/id-1/type", body: { type: "patient_record" }, collection: "default" }]);
    expect((await menu()).value).toBe("patient_record");
    expect(document.activeElement).toBe(await menu());
    expect(screen.queryByText("Suggested by the model")).toBeNull();
    expect(screen.getByText("case.pdf: type is now Patient record")).toBeTruthy();
  });

  it("keeps the choice and says why it was not stored", async () => {
    const refused = () => Response.json({ error: { code: "collection_changed", message: "Another collection is open." } }, { status: 409 });
    await openPage(typed("judgment", "model", refused).documents);
    await pick("study");
    await act(async () => fireEvent.click(save()!));
    expect(await screen.findByText("The type of case.pdf was not changed. Another collection is open.")).toBeTruthy();
    expect((await menu()).value).toBe("study");
    expect(save()).toBeTruthy();
  });

  it("still shows a type that is no longer offered, and no menu when none is", async () => {
    await openPage(typed("recipe", "user").documents);
    expect((await menu()).value).toBe("recipe");
    cleanup();
    await openPage(typed("judgment", "model").documents, false);
    expect(screen.queryByRole("combobox", { name: "Type of case.pdf" })).toBeNull();
  });

  it("reads a list without types as unknown", async () => {
    const { document_id, filename, file_type, chunk_count } = STORED;
    vi.stubGlobal("fetch", async () => Response.json([{ document_id, filename, file_type, chunk_count }]));
    expect(await listDocuments()).toEqual({ ok: true, value: [STORED] });
  });
});
