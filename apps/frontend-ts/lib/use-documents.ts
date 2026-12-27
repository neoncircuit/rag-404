import { useCallback, useEffect, useRef, useState } from "react";
import { checkFile, type ChosenFile, describeState, type FileState, type UploadLimits } from "./chosen-files";
import { addDocument, deleteDocument, listDocuments, previewDocument, setDocumentType, type StoredDocument, typeLabel } from "./documents-api";
import type { ApiError, ShownCollection } from "./request";
import type { Job, UseJobResult } from "./use-job";

/** The stored documents. A failed read is never shown as an empty list. */
export type DocumentList = { state: "loading" } | { state: "failed"; message: string } | { state: "ready"; documents: StoredDocument[] };

/** Values and actions exposed to the documents section. */
export interface UseDocumentsResult {
  list: DocumentList;
  /** Whether nothing was stored when the page was opened. */
  startedEmpty: boolean;
  files: ChosenFile[];
  /** Problem that belongs to no single file. */
  notice: string | null;
  /** Latest change, for screen readers. */
  announcement: string;
  reload: () => Promise<void>;
  choose: (files: File[]) => void;
  takeOff: (id: number) => void;
  addAll: () => void;
  tryAgain: (id: number) => void;
  preview: (id: number) => void;
  hidePreview: (id: number) => void;
  remove: (documents: StoredDocument[]) => void;
  setType: (document: StoredDocument, type: string) => void;
}

/**
 * Keep the stored documents and the files to add, and change them one job at a time.
 *
 * @param limits - File types and size that the server accepts.
 * @param jobs - Shared with everything else that changes the server.
 * @param shown - Collection that the changes are meant for.
 */
export function useDocuments(limits: UploadLimits, jobs: UseJobResult, shown: ShownCollection): UseDocumentsResult {
  const [list, setList] = useState<DocumentList>({ state: "loading" });
  const [startedEmpty, setStartedEmpty] = useState(false);
  const [files, setFiles] = useState<ChosenFile[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");
  // The queue runs across renders, so it reads the newest files here
  const latest = useRef<ChosenFile[]>([]);
  const isOpen = useRef(false);
  const lastId = useRef(0);
  const lastRead = useRef(0);
  const wasRead = useRef(false);

  const readList = useCallback(async () => {
    const read = ++lastRead.current;
    const result = await listDocuments();
    if (read !== lastRead.current) return; // A newer read is on its way
    if (!result.ok) {
      setList({ state: "failed", message: result.error.message });
      return;
    }
    if (!wasRead.current) setStartedEmpty(result.value.length === 0);
    wasRead.current = true;
    setList({ state: "ready", documents: result.value });
  }, []);

  useEffect(() => {
    isOpen.current = true;
    const start = async () => {
      await readList();
    };
    void start();
    return () => {
      isOpen.current = false; // Files that were not sent yet stay unsent
    };
  }, [readList]);

  const update = (next: ChosenFile[]) => {
    latest.current = next;
    setFiles(next);
  };
  const change = (id: number, values: Partial<ChosenFile>) =>
    update(latest.current.map((item) => (item.id === id ? { ...item, ...values } : item)));
  const setState = (item: ChosenFile, state: FileState) => {
    change(item.id, { state });
    setAnnouncement(`${item.file.name}: ${describeState(state)}`);
  };

  const run = (kind: Job, work: () => Promise<void>) =>
    jobs.run(kind, () => {
      setNotice(null);
      return work();
    });

  /** After "busy" or a change of collection every other file would get the same reply, so all of them wait for the next "Add". */
  const pauseQueue = (error: ApiError) => {
    update(latest.current.map((item) =>
      item.state.name === "waiting" || item.state.name === "adding" ? { ...item, state: { name: "ready" } } : item,
    ));
    setNotice(error.message);
  };

  const sendWaiting = async () => {
    while (isOpen.current) {
      const next = latest.current.find((item) => item.state.name === "waiting");
      if (!next) return;
      setState(next, { name: "adding" });
      const result = await addDocument(next.file, shown.current);
      if (!result.ok && (result.error.code === "busy" || result.error.code === "collection_changed")) return pauseQueue(result.error);
      setState(next, result.ok ? { name: "added", chunks: result.value } : { name: "failed", reason: result.error.message });
      await readList();
    }
  };

  const addWhere = (matches: (item: ChosenFile) => boolean) => {
    if (!latest.current.some(matches)) return;
    void run("add", () => {
      update(latest.current.map((item) => (matches(item) ? { ...item, state: { name: "waiting" } } : item)));
      return sendWaiting();
    });
  };

  const preview = (id: number) => {
    const item = latest.current.find((other) => other.id === id);
    if (!item || item.state.name === "rejected") return;
    void run("preview", async () => {
      change(id, { preview: { name: "loading" } });
      const result = await previewDocument(item.file);
      if (result.ok) {
        change(id, { preview: { name: "shown", preview: result.value } });
        setAnnouncement(`Preview of ${item.file.name} is shown`);
      } else if (result.error.code === "busy") {
        change(id, { preview: null });
        setNotice(result.error.message);
      } else {
        change(id, { preview: { name: "failed", error: result.error } });
      }
    });
  };

  const remove = (documents: StoredDocument[]) => {
    void run("delete", async () => {
      for (const { document_id, filename } of documents) {
        const result = await deleteDocument(document_id, shown.current);
        if (!result.ok) {
          setNotice(`${filename} was not deleted. ${result.error.message}`);
          break;
        }
        setAnnouncement(`${filename}: deleted`);
      }
      await readList();
    });
  };

  const setType = ({ document_id, filename }: StoredDocument, type: string) => {
    void run("type", async () => {
      const result = await setDocumentType(document_id, type, shown.current);
      if (result.ok) setAnnouncement(`${filename}: type is now ${typeLabel(type)}`);
      else setNotice(`The type of ${filename} was not changed. ${result.error.message}`);
      await readList();
    });
  };

  const choose = (chosen: File[]) => {
    const added = chosen.map((file): ChosenFile => ({ id: ++lastId.current, file, state: checkFile(file, limits), preview: null }));
    update([...latest.current, ...added]);
    const rejected = added.filter(({ state }) => state.name === "rejected");
    setAnnouncement([`Files chosen: ${added.length}`, ...rejected.map(({ file, state }) => `${file.name}: ${describeState(state)}`)].join(". "));
  };

  return {
    list, startedEmpty, files, notice, announcement, choose, preview, remove, setType,
    reload: readList,
    takeOff: (id) => update(latest.current.filter((item) => item.id !== id || item.state.name === "adding")),
    addAll: () => addWhere((item) => item.state.name === "ready"),
    tryAgain: (id) => addWhere((item) => item.id === id && item.state.name === "failed"),
    hidePreview: (id) => change(id, { preview: null }),
  };
}
