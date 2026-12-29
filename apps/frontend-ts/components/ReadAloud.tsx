import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { localVoice, onVoicesChanged, speak, stopSpeech, toSpeech } from "../lib/speech";
import { ActionButton } from "./ActionButton";

/** Properties of {@link ReadAloud}. */
export interface ReadAloudProps {
  text: string;
  /** Spoken before the text, for what a listener does not see. */
  warning?: string;
}

/** Button that speaks a text with a voice of this computer. Not shown if there is none. */
export function ReadAloud({ text, warning }: ReadAloudProps) {
  const hasVoice = useSyncExternalStore(onVoicesChanged, () => localVoice() !== null, () => false);
  const [isReading, setIsReading] = useState(false);
  const reading = useRef<object | null>(null); // Names the speech of this button, so late reports of an older one are ignored
  const kept = useRef<SpeechSynthesisUtterance[]>([]);

  useEffect(() => {
    const leave = () => {
      if (reading.current) stopSpeech();
    };
    window.addEventListener("pagehide", leave);
    return () => {
      window.removeEventListener("pagehide", leave);
      leave();
    };
  }, []);

  const end = () => {
    reading.current = null;
    setIsReading(false);
  };
  const start = () => {
    const mine = {};
    reading.current = mine;
    setIsReading(true);
    kept.current = speak([...(warning ? [warning] : []), ...toSpeech(text)], () => {
      if (reading.current === mine) end();
    });
  };
  const stop = () => {
    end();
    stopSpeech();
  };

  if (!hasVoice) return null;
  return <ActionButton onClick={isReading ? stop : start}>{isReading ? "Stop reading" : "Read aloud"}</ActionButton>;
}
