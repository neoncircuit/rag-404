import type { ReactNode } from "react";
import { useConfirm } from "../lib/use-confirm";
import { ActionButton } from "./ActionButton";

/** Properties of {@link ConfirmDelete}. */
export interface ConfirmDeleteProps {
  /** Text of the button, such as "Delete all". */
  label: string;
  question: ReactNode;
  isOff: boolean;
  onConfirm: () => void;
}

/** Button that asks once before it deletes. */
export function ConfirmDelete({ label, question, isOff, onConfirm }: ConfirmDeleteProps) {
  const { isAsking, setIsAsking, openButton, cancelButton } = useConfirm();
  if (!isAsking) return <ActionButton ref={openButton} isOff={isOff} onClick={() => setIsAsking(true)}>{label}</ActionButton>;
  return (
    <div role="group" aria-label={label} className="flex basis-full flex-wrap items-center justify-between gap-x-4 gap-y-2">
      <p className="min-w-0 flex-1 basis-48">{question}</p>
      <div className="flex gap-2">
        <ActionButton
          look="main"
          isOff={isOff}
          onClick={() => {
            setIsAsking(false);
            onConfirm();
          }}
        >
          {label}
        </ActionButton>
        <ActionButton ref={cancelButton} onClick={() => setIsAsking(false)}>Cancel</ActionButton>
      </div>
    </div>
  );
}
