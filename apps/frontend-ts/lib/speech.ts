const MAX_PART_CHARS = 200; // Some browsers go silent in the middle of a long part

const speech = () => (typeof window === "undefined" ? undefined : window.speechSynthesis);

/**
 * Turn an answer into parts to speak, without formatting, source marks such as [1] and lines that only list sources.
 *
 * @param answer - Text of the model.
 * @returns Lines, divided between sentences where they are long.
 */
export function toSpeech(answer: string): string[] {
  return answer
    .split("\n")
    .map((line) =>
      line
        .replace(/^\s*(?:#+|[-*•])\s+/, "")
        .replace(/\*+/g, "")
        .replace(/\b(documents?|sources?|passages?) \[(\d{1,2})\]/gi, "$1 $2")
        .replace(/\[\d{1,2}(?:\s*,\s*\d{1,2})*\]/g, "") // Years such as [1977] stay
        .replace(/\(\s*\)/g, "")
        .replace(/\s+([.,;:!?])/g, "$1")
        .replace(/\s+/g, " ")
        .trim(),
    )
    .filter((line) => /[\p{L}\p{N}]/u.test(line) && !/^(?:sources?|citations?|references?)[\s:,.;]*$/i.test(line))
    .flatMap(divide);
}

function divide(line: string): string[] {
  const parts: string[] = [];
  for (const sentence of line.split(/(?<=[.!?])\s+/)) {
    const joined = parts.length > 0 ? `${parts.at(-1)} ${sentence}` : sentence;
    if (parts.length > 0 && joined.length <= MAX_PART_CHARS) parts[parts.length - 1] = joined;
    else parts.push(sentence);
  }
  return parts;
}

/**
 * Find an English voice that works on this computer. Other voices send the text to a server of the browser's maker.
 *
 * @returns The voice that is set as default if it qualifies, or the first one that does.
 */
export function localVoice(): SpeechSynthesisVoice | null {
  const voices = (speech()?.getVoices() ?? []).filter(({ localService, lang }) => localService === true && /^en\b/i.test(lang));
  return voices.find((voice) => voice.default) ?? voices[0] ?? null;
}

/** Call a function whenever the list of voices changes, which arrives after the page in some browsers. */
export function onVoicesChanged(listener: () => void): () => void {
  speech()?.addEventListener("voiceschanged", listener);
  return () => speech()?.removeEventListener("voiceschanged", listener);
}

/** End all speech of the page. */
export function stopSpeech(): void {
  speech()?.cancel();
}

/**
 * Speak parts one after the other, instead of whatever is spoken now.
 *
 * @param parts - Texts to speak.
 * @param onEnd - Called once, when the last part is done or the speech was ended.
 * @returns The parts. A browser may drop speech that nothing refers to, so keep them until the end.
 */
export function speak(parts: string[], onEnd: () => void): SpeechSynthesisUtterance[] {
  stopSpeech();
  const voice = localVoice();
  if (voice === null || parts.length === 0) {
    onEnd();
    return [];
  }
  let isDone = false;
  const finish = () => {
    if (!isDone) onEnd();
    isDone = true;
  };
  const utterances = parts.map((part) => {
    const utterance = new SpeechSynthesisUtterance(part);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.onerror = finish;
    return utterance;
  });
  utterances[utterances.length - 1]!.onend = finish;
  utterances.forEach((utterance) => speech()?.speak(utterance));
  return utterances;
}
