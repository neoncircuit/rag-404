import { vi } from "vitest";

/** A voice as the browser lists it. */
export const voice = (name: string, lang = "en-US", localService = true, isDefault = false) =>
  ({ name, lang, localService, default: isDefault, voiceURI: name }) as SpeechSynthesisVoice;

class Utterance {
  voice: SpeechSynthesisVoice | null = null;
  lang = "";
  onend: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor(readonly text: string) {}
}

/** Put a speech function into the browser that speaks only when told to. */
export function fakeSpeech(voices: SpeechSynthesisVoice[]) {
  const target = new EventTarget();
  const state = { voices, queue: [] as Utterance[], spoken: [] as Utterance[] };
  const speech = Object.assign(target, {
    getVoices: () => [...state.voices],
    speak: (utterance: Utterance) => {
      state.queue.push(utterance);
      state.spoken.push(utterance);
    },
    cancel: vi.fn(() => {
      const dropped = state.queue;
      state.queue = [];
      dropped.forEach(({ onerror }) => onerror?.());
    }),
  });
  vi.stubGlobal("speechSynthesis", speech);
  vi.stubGlobal("SpeechSynthesisUtterance", Utterance);
  return {
    state,
    cancel: speech.cancel,
    /** The list of voices arrives after the page in some browsers. */
    load: (loaded: SpeechSynthesisVoice[]) => {
      state.voices = loaded;
      target.dispatchEvent(new Event("voiceschanged"));
    },
    finish: () => {
      while (state.queue.length > 0) state.queue.shift()?.onend?.();
    },
    said: () => state.spoken.map(({ text }) => text),
  };
}
