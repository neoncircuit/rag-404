import type { ReactNode, Ref } from "react";

const LOOKS = {
  main: "bg-accent text-on-accent hover:opacity-90",
  plain: "border border-control bg-surface text-text hover:bg-page",
};

/** Properties of {@link ActionButton}. */
export interface ActionButtonProps {
  children: ReactNode;
  /** Whole name for screen readers. It must start with the visible text. */
  label?: string;
  isOff?: boolean;
  isExpanded?: boolean;
  look?: keyof typeof LOOKS;
  onClick: () => void;
  ref?: Ref<HTMLButtonElement>;
}

/** Button that keeps the keyboard focus while it is off, which a disabled button would lose. */
export function ActionButton({ children, label, isOff = false, isExpanded, look = "plain", onClick, ref }: ActionButtonProps) {
  return (
    <button
      ref={ref}
      type="button"
      aria-label={label}
      aria-disabled={isOff}
      aria-expanded={isExpanded}
      onClick={() => {
        if (!isOff) onClick();
      }}
      className={`rounded-look px-3 py-1.5 text-sm aria-disabled:cursor-default aria-disabled:opacity-50 ${LOOKS[look]}`}
    >
      {children}
    </button>
  );
}
