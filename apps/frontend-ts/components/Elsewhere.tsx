import { ActionButton } from "./ActionButton";

/** Properties of {@link Elsewhere}. */
export interface ElsewhereProps {
  collection: string;
  /** Why it could not be opened, after a try. */
  problem: string | null;
  isOff: boolean;
  onOpen: () => void;
}

/** Shown in a chat that cannot go on, because its collection is not open. */
export function Elsewhere({ collection, problem, isOff, onOpen }: ElsewhereProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-look border border-line bg-surface px-3 py-2 text-sm wrap-anywhere">
      <div className="min-w-0 flex-1 basis-48">
        <p>This chat belongs to collection {collection}, which is not open.</p>
        {problem && <p role="alert" className="text-error">Collection {collection} could not be opened. {problem}</p>}
      </div>
      <ActionButton isOff={isOff} onClick={onOpen}>Open {collection}</ActionButton>
    </div>
  );
}
