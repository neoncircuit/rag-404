/** A part of the side panel. */
export type PanelName = "documents" | "settings";

/** Properties of {@link TopBar}. */
export interface TopBarProps {
  title: string;
  /** Shown below the title, such as the collection. */
  detail: string | null;
  /** Null while the documents are being read. */
  documentCount: number | null;
  panel: PanelName | null;
  onPanelChange: (panel: PanelName | null) => void;
}

/** What is on the screen, and the buttons of the side panel. */
export function TopBar({ title, detail, documentCount, panel, onPanelChange }: TopBarProps) {
  const buttons: [PanelName, string][] = [
    ["documents", `Documents${documentCount === null ? "" : ` (${documentCount})`}`],
    ["settings", "Settings"],
  ];
  return (
    <div className="z-5 flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-line bg-page px-4 py-2 text-sm md:sticky md:top-0 md:h-14 md:flex-nowrap">
      <div className="min-w-32 flex-1">
        <p className="truncate font-medium">{title}</p>
        {detail && <p className="truncate text-xs text-muted">{detail}</p>}
      </div>
      <div className="flex gap-2">
        {buttons.map(([name, label]) => (
          <button
            key={name}
            type="button"
            aria-expanded={panel === name}
            onClick={() => onPanelChange(panel === name ? null : name)}
            className="rounded-look border border-control bg-surface px-3 py-1.5 hover:bg-page aria-expanded:border-accent aria-expanded:text-accent"
          >
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}
