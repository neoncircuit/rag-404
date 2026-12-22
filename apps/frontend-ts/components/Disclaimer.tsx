import type { ChatDomain } from "../lib/api-types";

/** Properties of {@link Disclaimer}. */
export interface DisclaimerProps {
  domain: ChatDomain;
}

/** Show the persistent professional-domain disclaimer. */
export function Disclaimer({ domain }: DisclaimerProps) {
  if (domain === "medical") {
    return <p role="note" className="text-sm text-gray-700">Medical domain: answers are for informational purposes only and are not clinical or medical advice. Verify against primary sources and professional judgment.</p>;
  }
  if (domain === "legal") {
    return <p role="note" className="text-sm text-gray-700">Legal domain: answers are for research assistance only and are not legal advice. Verify citations against the source documents and qualified counsel.</p>;
  }
  return null;
}
