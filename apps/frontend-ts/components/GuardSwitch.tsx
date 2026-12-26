/** Properties of {@link GuardSwitch}. */
export interface GuardSwitchProps {
  isOn: boolean;
  onChange: (isOn: boolean) => void;
}

/** Switch for refusing questions that tell the app to ignore the documents. The other safety checks always run. */
export function GuardSwitch({ isOn, onChange }: GuardSwitchProps) {
  return (
    <label
      title="Refuses questions that tell the app to ignore your documents or to state a given claim. All other safety checks always run."
      className="flex items-center gap-2 text-sm"
    >
      <input
        type="checkbox"
        role="switch"
        checked={isOn}
        onChange={(event) => onChange(event.currentTarget.checked)}
        className="size-4 accent-accent"
      />
      Block suspicious questions
    </label>
  );
}
