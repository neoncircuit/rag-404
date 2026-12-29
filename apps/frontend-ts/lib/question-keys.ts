import type { KeyboardEvent } from "react";

/** Whether a key press in a question field means "send": Enter without Shift, unless it confirms a suggestion. */
export function isSendKey(event: KeyboardEvent): boolean {
  // 229: Safari reports the Enter that confirms a suggestion this way, after composing has ended
  return event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing && event.keyCode !== 229;
}
