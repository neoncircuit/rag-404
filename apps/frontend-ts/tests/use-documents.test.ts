import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useDocuments } from "../lib/use-documents";
import { useJob } from "../lib/use-job";
import { fakeServer, STORED } from "./fake-server";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("starts no document job while an answer is written, whatever the buttons do", async () => {
  const calls: string[] = [];
  fakeServer([], { documents: (method) => (calls.push(method), Response.json([STORED])) });
  const { result } = renderHook(() => useDocuments({ upload_mb: 50, upload_types: [".txt"] }, useJob(true), { current: null }));
  await waitFor(() => expect(result.current.list.state).toBe("ready"));
  act(() => result.current.choose([new File(["x"], "a.txt")]));
  act(() => {
    result.current.addAll();
    result.current.preview(1);
    result.current.remove([STORED]);
  });
  expect(calls).toEqual(["GET"]);
  expect(result.current.files[0]?.state).toEqual({ name: "ready" });
});
