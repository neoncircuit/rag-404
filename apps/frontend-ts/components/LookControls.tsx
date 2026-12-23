import {
  isMode,
  isScheme,
  MODE_LABELS,
  MODES,
  type Look,
  type Mode,
  SCHEME_LABELS,
  SCHEMES,
  type Scheme,
} from "../lib/look";

/** Properties of {@link LookControls}. */
export interface LookControlsProps {
  look: Look;
  onSchemeChange: (scheme: Scheme) => void;
  onModeChange: (mode: Mode) => void;
}

/** The two header selects for the colour scheme and light/dark mode. */
export function LookControls({ look, onSchemeChange, onModeChange }: LookControlsProps) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs">
      <div className="flex items-center gap-2">
        <label htmlFor="look-scheme" className="text-muted">Colours</label>
        <select
          id="look-scheme"
          className="rounded-look border border-control bg-surface px-2 py-1 text-text"
          value={look.scheme}
          onChange={(event) => {
            const next = event.currentTarget.value;
            if (isScheme(next)) onSchemeChange(next);
          }}
        >
          {SCHEMES.map((scheme) => (
            <option key={scheme} value={scheme}>{SCHEME_LABELS[scheme]}</option>
          ))}
        </select>
      </div>
      <div className="flex items-center gap-2">
        <label htmlFor="look-mode" className="text-muted">Mode</label>
        <select
          id="look-mode"
          className="rounded-look border border-control bg-surface px-2 py-1 text-text"
          value={look.mode}
          onChange={(event) => {
            const next = event.currentTarget.value;
            if (isMode(next)) onModeChange(next);
          }}
        >
          {MODES.map((mode) => (
            <option key={mode} value={mode}>{MODE_LABELS[mode]}</option>
          ))}
        </select>
      </div>
    </div>
  );
}
