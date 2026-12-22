import { useEffect, useRef } from "react";

const NEAR_BOTTOM_PX = 40;

/**
 * Keep the end of the page in view while it grows, unless the reader has scrolled up.
 *
 * @param content - Value that changes whenever the page grows.
 * @param count - Number of questions. A new one always scrolls to the end.
 */
export function useFollow(content: unknown, count: number): void {
  const follows = useRef(true);

  useEffect(() => {
    const onScroll = () => {
      const { scrollHeight, scrollTop, clientHeight } = document.documentElement;
      follows.current = scrollHeight - scrollTop - clientHeight < NEAR_BOTTOM_PX;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    follows.current = true;
  }, [count]);

  useEffect(() => {
    const page = document.documentElement;
    if (follows.current) page.scrollTop = page.scrollHeight;
  }, [content, count]);
}
