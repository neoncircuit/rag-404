import { ActionButton } from "./ActionButton";

/** Properties of {@link ReadProblem}. */
export interface ReadProblemProps {
  children: string;
  onRetry: () => void;
}

/** Says that something could not be read, with a way to try again. */
export function ReadProblem({ children, onRetry }: ReadProblemProps) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-3 text-error">
      <p>{children}</p>
      <ActionButton onClick={onRetry}>Try again</ActionButton>
    </div>
  );
}
