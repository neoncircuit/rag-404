import { typeLabel } from "../lib/documents-api";

/** Properties of {@link TypeFilter}. */
export interface TypeFilterProps {
  /** Types to choose from. */
  types: string[];
  chosen: string[];
  onChange: (chosen: string[]) => void;
}

/** Limits the next questions to documents of the chosen types. */
export function TypeFilter({ types, chosen, onChange }: TypeFilterProps) {
  return (
    <fieldset className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      <legend className="float-left mr-4 font-medium">Search only in</legend>
      {types.map((type) => (
        <label key={type} className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={chosen.includes(type)}
            onChange={(event) => onChange(event.currentTarget.checked ? types.filter((other) => other === type || chosen.includes(other)) : chosen.filter((other) => other !== type))}
            className="size-4 accent-accent"
          />
          {typeLabel(type)}
        </label>
      ))}
      {chosen.length === 0 && <span className="text-muted">None chosen: all documents are searched</span>}
    </fieldset>
  );
}
