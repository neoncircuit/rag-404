import { useEffect, useRef, useState } from "react";
import type { UseModelsResult } from "../lib/use-models";
import { ActionButton } from "./ActionButton";
import { ReadProblem } from "./ReadProblem";

/** Properties of {@link ModelMenu}. */
export interface ModelMenuProps {
  models: UseModelsResult;
  /** Side of the button with more room. The list is as wide as the nearest positioned element allows. */
  opens: "up" | "down";
}

/** Button with the list of installed models. A select would switch the model with every arrow key. */
export function ModelMenu({ models: { read, reload, current, isBlocked, choose }, opens }: ModelMenuProps) {
  const [isOpen, setOpen] = useState(false);
  const area = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    const closeOutside = ({ target }: PointerEvent) => {
      if (!(target instanceof Node && area.current?.contains(target))) setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, [isOpen]);

  const close = () => {
    setOpen(false);
    button.current?.focus();
  };

  return (
    <div
      ref={area}
      onKeyDown={(event) => {
        if (event.key === "Escape" && isOpen) close();
      }}
      onBlur={({ currentTarget, relatedTarget }) => {
        if (relatedTarget && !currentTarget.contains(relatedTarget)) setOpen(false);
      }}
    >
      <ActionButton ref={button} isOff={isBlocked} isExpanded={isOpen} onClick={() => setOpen(!isOpen)}>AI model: {current ?? "unknown"}</ActionButton>
      {isOpen && (
        <div
          role="group"
          aria-label="Models"
          className={`absolute right-0 z-20 max-h-80 w-full max-w-xs overflow-y-auto rounded-look border border-control bg-surface p-1 text-sm shadow-lg wrap-anywhere ${opens === "up" ? "bottom-full mb-2" : "top-full mt-2"}`}
        >
          {read.state === "loading" && <p className="px-2 py-1.5 text-muted">Reading the models…</p>}
          {read.state === "failed" && <ReadProblem onRetry={() => void reload()}>{`The models could not be read. ${read.message}`}</ReadProblem>}
          {read.state === "ready" && <p className="px-2 py-1.5 text-xs text-muted">Installed AI models (LLMs). The one in use writes your answers and summaries.</p>}
          {read.state === "ready" && read.value.models.map(({ name, size_gb, tested }) => (
            <button
              key={name}
              type="button"
              aria-current={name === current ? "true" : undefined}
              onClick={() => {
                close();
                choose(name);
              }}
              className="block w-full rounded-look border-l-3 border-transparent px-2 py-1.5 text-left hover:bg-page aria-[current]:border-accent"
            >
              <span className="block font-medium">{name}</span>
              <span className="block text-xs text-muted">{size_gb.toFixed(1)} GB · {tested ? "tested" : "not tested"}{name === current ? " · in use" : ""}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

/** What to know about the model in use: a change, or a reason for care. */
export function ModelNote({ models: { read, current, notice } }: { models: UseModelsResult }) {
  const used = read.state === "ready" ? read.value.models.find(({ name }) => name === current) : null;
  const care = used === undefined ? `${current} is not installed. Choose another model.` : used?.tested === false ? `${current} was not tested with this app. Check its answers closely.` : null;
  return (
    <>
      {notice && <p role={notice.isError ? "alert" : "status"} className={`text-sm ${notice.isError ? "text-error" : "text-muted"}`}>{notice.text}</p>}
      {care && <p className="text-sm text-muted">{care}</p>}
    </>
  );
}
