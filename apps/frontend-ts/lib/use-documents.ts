import { useCallback, useEffect, useRef, useState } from "react";
import { checkFile, type ChosenFile, describeState, type FileState, type UploadLimits } from "./chosen-files";
import { addDocument, deleteDocument, listDocuments, previewDocument, type StoredDocument } from "./documents-api";
import type { ApiError } from "./request";

/** The stored documents. A failed read is never shown as an empty list. */
export type DocumentList = { state: "loading" } | { state: "failed"; message: string } | { state: "ready"; documents: StoredDocument[] };

/** What the server is doing with a document. */
export type DocumentJob = "add" | "preview" | "delete";

/** Values and actions exposed to the documents section. */
export interface UseDocumentsResult {
  list: DocumentList;
  /** Whether nothing was stored when the page was opened. */
  startedEmpty: boolean;
  files: ChosenFile[];
  job: DocumentJob | null;
  /** Problem that belongs to no single file. */
  notice: string | null;
  /** Latest change, for screen readers. */
  announcement: string;
  reload: () => void;
  choose: (files: File[]) => void;
  takeOff: (id: number) => void;
  addAll: () => void;
  tryAgain: (id: number) => void;
  preview: (id: number) => void;
  hidePreview: (id: number) => void;
  remove: (document: StoredDocument) => void;
}

/**
 * Keep the stored documents and the files to add, and run one document job at a time.
 *
 * @param limits - File types and size that the server accepts.
 * @param isAnswering - Whether an answer is being written. The server does only one thing at a time.
 */
export function useDocuments(limits: UploadLimits, isAnswering: boolean): UseDocumentsResult {
  const [list, setList] = useState<DocumentList>({ state: "loading" });
  const [startedEmpty, setStartedEmpty] = useState(false);
  const [files, setFiles] = useState<ChosenFile[]>([]);
  const [job, setJob] = useState<DocumentJob | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");
  // The queue runs across renders, so it reads the newest files here
  const latest = useRef<ChosenFile[]>([]);
  const isWorking = useRef(false);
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

  const run = async (kind: DocumentJob, work: () => Promise<void>) => {
    if (isWorking.current || isAnswering) return;
    isWorking.current = true;
    setNotice(null);
    setJob(kind);
    await work();
    isWorking.current = false;
    setJob(null);
  };

  /** After "busy" every other file would get the same reply, so all of them wait for the next "Add". */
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
      const result = await addDocument(next.file);
      if (!result.ok && result.error.code === "busy") return pauseQueue(result.error);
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

  const remove = ({ document_id, filename }: StoredDocument) => {
    void run("delete", async () => {
      const result = await deleteDocument(document_id);
      if (result.ok) setAnnouncement(`${filename}: deleted`);
      else setNotice(`${filename} was not deleted. ${result.error.message}`);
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
    list, startedEmpty, files, job, notice, announcement, choose, preview, remove,
    reload: () => void readList(),
    takeOff: (id) => update(latest.current.filter((item) => item.id !== id || item.state.name === "adding")),
    addAll: () => addWhere((item) => item.state.name === "ready"),
    tryAgain: (id) => addWhere((item) => item.id === id && item.state.name === "failed"),
    hidePreview: (id) => change(id, { preview: null }),
  };
}
