import type { ChatDomain } from "../lib/api-types";

const LABELS: Record<ChatDomain, string> = { default: "General", legal: "Legal", medical: "Medical" };

/** Properties of {@link DomainSelect}. */
export interface DomainSelectProps {
  value: ChatDomain;
  options: ChatDomain[];
  onChange: (domain: ChatDomain) => void;
}

/** Labelled domain select whose value is the only chat setting sent. */
export function DomainSelect({ value, options, onChange }: DomainSelectProps) {
  return (
    <div className="flex items-center gap-2">
      <label htmlFor="domain" className="font-medium">Domain</label>
      <select
        id="domain"
        className="rounded border border-gray-400 px-2 py-1.5"
        value={value}
        onChange={(event) => {
          const next = event.currentTarget.value;
          if (next === "default" || next === "legal" || next === "medical") onChange(next);
        }}
      >
        {options.map((option) => <option key={option} value={option}>{LABELS[option]}</option>)}
      </select>
    </div>
  );
}
