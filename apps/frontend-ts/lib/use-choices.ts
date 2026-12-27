import { useEffect, useState } from "react";
import { type ApiSettings, FALLBACK_SETTINGS, getSettings, type RangeName } from "./api";
import type { ChatDomain } from "./api-types";
import type { CompareChoices } from "./use-compare";

/** Number settings that differ from the defaults. */
export type ChangedSettings = Partial<Record<RangeName, number>>;

/** What the server offers, and what the user has chosen from it for all chats. */
export interface UseChoicesResult {
  settings: ApiSettings;
  domain: ChatDomain;
  setDomain: (domain: ChatDomain) => void;
  /** Null when the server decides, and then there is no switch. */
  guard: boolean | null;
  setGuard: (isOn: boolean) => void;
  /** Document types to search. Empty for all documents. */
  types: string[];
  setTypes: (types: string[]) => void;
  changed: ChangedSettings;
  setChanged: (changed: ChangedSettings) => void;
  /** Domain and switch, as they are sent. */
  choices: CompareChoices;
}

/** Read the settings of the server once, and keep the choices until the page is closed. */
export function useChoices(): UseChoicesResult {
  const [settings, setSettings] = useState(FALLBACK_SETTINGS);
  const [chosenDomain, setDomain] = useState<ChatDomain | null>(null);
  const [chosenGuard, setGuard] = useState<boolean | null>(null);
  const [types, setTypes] = useState<string[]>([]);
  const [changed, setChanged] = useState<ChangedSettings>({});
  const domain = chosenDomain ?? settings.domain.default;
  const guard = settings.refuse_injection === null ? null : (chosenGuard ?? settings.refuse_injection);

  useEffect(() => {
    const controller = new AbortController();
    void getSettings(controller.signal).then((next) => {
      if (next) setSettings(next);
    });
    return () => controller.abort();
  }, []);

  const choices = { domain, ...(guard === null ? {} : { refuse_injection: guard }) };
  return { settings, domain, setDomain, guard, setGuard, types, setTypes, changed, setChanged, choices };
}
