import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QuestionBox } from "../components/QuestionBox";
import { StatusLine } from "../components/StatusLine";
import { STATUS } from "./fake-server";

afterEach(cleanup);

function openBox(text: string) {
  const onAsk = vi.fn();
  render(<QuestionBox limit={1000} answering={false} blockedReason={null} onAsk={onAsk} onStop={() => undefined} />);
  const box = screen.getByLabelText("Question");
  fireEvent.change(box, { target: { value: text } });
  return { box, onAsk };
}

describe("question box", () => {
  it("sends with Enter, but not with Shift+Enter or the Enter of a suggestion", () => {
    const { box, onAsk } = openBox("question");
    // fireEvent returns false when the default action, here the new line, was prevented
    expect(fireEvent.keyDown(box, { key: "Enter", shiftKey: true })).toBe(true);
    fireEvent.keyDown(box, { key: "Enter", isComposing: true });
    fireEvent.keyDown(box, { key: "Enter", keyCode: 229 });
    expect(onAsk).not.toHaveBeenCalled();
    fireEvent.keyDown(box, { key: "Enter" });
    expect(onAsk).toHaveBeenCalledExactlyOnceWith("question");
  });

  it.each([
    ["blank text", " \n ", 0],
    ["1000 characters", "😀" + "a".repeat(999), 1],
    ["1001 characters", "😀" + "a".repeat(1000), 0],
  ])("handles %s", (_name, text, sent) => {
    const { box, onAsk } = openBox(text);
    expect(screen.getByRole("button", { name: "Send" }).hasAttribute("disabled")).toBe(sent === 0);
    fireEvent.keyDown(box, { key: "Enter" });
    expect(onAsk).toHaveBeenCalledTimes(sent);
  });
});

describe("status line", () => {
  it.each([
    [undefined, "Checking the server…"],
    [null, "Server unreachable"],
    [{ ...STATUS, ready: false }, "Model is loading…"],
    [{ ...STATUS, llm_reachable: false }, "The language model is not reachable. Is Ollama running?"],
    [{ ...STATUS, ready: false, llm_reachable: false }, "The language model is not reachable. Is Ollama running?"],
    [{ ...STATUS, ready: false, llm_reachable: false, backend: "llama_cpp" }, "Model is loading…"],
    [{ ...STATUS, chunks: 0 }, "No documents yet. Add one under Documents."],
    [{ ...STATUS, chunks: null }, "qwen2.5:7b"],
    [STATUS, "qwen2.5:7b · 4 chunks"],
  ])("describes %j", (status, text) => {
    render(<StatusLine status={status} />);
    expect(screen.getByRole("status").textContent).toBe(text);
  });
});
