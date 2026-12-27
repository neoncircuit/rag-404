import { useEffect, useLayoutEffect, useRef } from "react";

const NEAR_BOTTOM_PX = 40;

/**
 * Keep the end of the page in view while it grows, unless the reader has scrolled up.
 *
 * @param content - Value that changes whenever the page grows.
 * @param count - Names the chat and its number of questions. A change always scrolls to the end.
 * @param isShown - Whether the conversation is on the screen. When it comes back, so does the reader's place.
 */
export function useFollow(content: unknown, count: string, isShown: boolean): void {
  const follows = useRef(true);
  const place = useRef(0);

  useEffect(() => {
    if (!isShown) return;
    const onScroll = () => {
      const { scrollHeight, scrollTop, clientHeight } = document.documentElement;
      follows.current = scrollHeight - scrollTop - clientHeight < NEAR_BOTTOM_PX;
      place.current = scrollTop;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [isShown]);

  useEffect(() => {
    follows.current = true;
  }, [count]);

  useEffect(() => {
    const page = document.documentElement;
    if (isShown && follows.current) page.scrollTop = page.scrollHeight;
  }, [content, count, isShown]);

  // Before the browser paints, so the other view never flashes at the old place
  useLayoutEffect(() => {
    document.documentElement.scrollTop = isShown ? place.current : 0;
  }, [isShown]);
}
