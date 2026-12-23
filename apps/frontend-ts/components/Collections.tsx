import { useState } from "react";
import { createCollection, deleteCollection, listCollections, openCollection } from "../lib/library-api";
import type { ApiError } from "../lib/request";
import type { UseJobResult } from "../lib/use-job";
import { useRead } from "../lib/use-read";
import { ActionButton } from "./ActionButton";
import { ConfirmDelete } from "./ConfirmDelete";
import { ReadProblem } from "./ReadProblem";

/** Properties of {@link Collections}. */
export interface CollectionsProps {
  jobs: UseJobResult;
  /** Name from the server status. A change means that another collection was opened. */
  opened: string | null;
  /** Called after opening another collection, before the job ends. */
  onOpened: (name: string) => Promise<void>;
}

const NAME = /^[a-zA-Z0-9][a-zA-Z0-9._-]{1,61}[a-zA-Z0-9]$/; // Same rule as docs/web_api.md
const FIELD = "max-w-full rounded-look border border-control bg-surface px-2 py-1.5 text-text";

/** Choose, create and delete collections, which keep documents apart. */
export function Collections({ jobs, opened, onOpened }: CollectionsProps) {
  const { read, reload, replace } = useRead(listCollections, opened);
  const [picked, setPicked] = useState<string | null>(null);
  const [newName, setNewName] = useState("");
  const [notice, setNotice] = useState<{ text: string; isError: boolean } | null>(null);
  if (read.state === "loading") return <p className="text-muted">Reading the collections…</p>;
  if (read.state === "failed") return <ReadProblem onRetry={() => void reload()}>{`The collections could not be read. ${read.message}`}</ReadProblem>;

  const { current, collections } = read.value;
  const chosen = picked !== null && collections.includes(picked) ? picked : current;
  const isCurrent = chosen === current;
  const name = newName.trim();
  const isUsable = NAME.test(name);

  const run = (work: () => Promise<{ ok: true } | { ok: false; error: ApiError }>, success: string) =>
    void jobs.run("collection", async () => {
      setNotice(null);
      const result = await work();
      setNotice({ text: result.ok ? success : result.error.message, isError: !result.ok });
      if (!result.ok) await reload(); // The list may be out of date
    });

  const open = async (target: string) => {
    const result = await openCollection(target);
    if (result.ok) {
      replace(result.value);
      setPicked(null);
      await onOpened(result.value.current);
    }
    return result;
  };

  const create = () => {
    if (!isUsable || jobs.isBlocked) return;
    run(async () => {
      const created = await createCollection(name);
      if (!created.ok) return created;
      setNewName("");
      return open(name);
    }, `Collection ${name} was created and is open.`);
  };

  const remove = () =>
    run(async () => {
      const result = await deleteCollection(chosen);
      if (result.ok) await reload();
      return result;
    }, `Collection ${chosen} was deleted.`);

  return (
    <div role="group" aria-label="Collections" className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor="collection" className="font-medium">Collection</label>
        <select id="collection" value={chosen} onChange={(event) => setPicked(event.currentTarget.value)} className={FIELD}>
          {collections.map((item) => <option key={item} value={item}>{item}{item === current ? " (open)" : ""}</option>)}
        </select>
        <ActionButton isOff={isCurrent || jobs.isBlocked} onClick={() => run(() => open(chosen), `Collection ${chosen} is open.`)}>Open</ActionButton>
        <ConfirmDelete
          key={chosen}
          label="Delete collection"
          question={<>Delete <strong>{chosen}</strong> with all its documents?</>}
          isOff={isCurrent || jobs.isBlocked}
          onConfirm={remove}
        />
      </div>
      <form
        className="flex flex-wrap items-center gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          create();
        }}
      >
        <label htmlFor="new-collection" className="font-medium">New collection</label>
        <input
          id="new-collection"
          value={newName}
          autoComplete="off"
          aria-describedby="collection-rule"
          onChange={(event) => setNewName(event.currentTarget.value)}
          className={`${FIELD} w-48`}
        />
        <ActionButton isOff={!isUsable || jobs.isBlocked} onClick={create}>Create</ActionButton>
        <p id="collection-rule" className={`basis-full ${name !== "" && !isUsable ? "text-error" : "text-muted"}`}>
          3–63 letters, digits, “.”, “_” or “-”, without spaces. It must start and end with a letter or digit.
        </p>
      </form>
      <p className="text-muted">Questions are answered from the open collection only. After opening another one, earlier answers stay on the screen but are not used for new questions.</p>
      {notice && <p role={notice.isError ? "alert" : "status"} className={notice.isError ? "text-error" : ""}>{notice.text}</p>}
    </div>
  );
}
