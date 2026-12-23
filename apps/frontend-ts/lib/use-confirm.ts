import { useEffect, useRef, useState } from "react";

/** State of a question before deleting. The keyboard focus goes to "Cancel", and back afterwards. */
export function useConfirm() {
  const [isAsking, setIsAsking] = useState(false);
  const cancelButton = useRef<HTMLButtonElement>(null);
  const openButton = useRef<HTMLButtonElement>(null);
  const wasAsking = useRef(false);

  useEffect(() => {
    if (isAsking) cancelButton.current?.focus();
    else if (wasAsking.current) openButton.current?.focus();
    wasAsking.current = isAsking;
  }, [isAsking]);

  return { isAsking, setIsAsking, cancelButton, openButton };
}
