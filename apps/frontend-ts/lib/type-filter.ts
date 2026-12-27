import type { StoredDocument } from "./documents-api";

/**
 * Types that a question can be limited to.
 *
 * @param documents - Documents of the open collection.
 * @param types - Types the server accepts, in the order to show them.
 * @param chosen - Types that are chosen now. They stay, so a search never widens by itself.
 * @returns Nothing when there is no choice to make.
 */
export function offeredTypes(documents: StoredDocument[], types: string[], chosen: string[]): string[] {
  // The server also counts a type that is no longer on its list as unknown
  const present = new Set(documents.map(({ document_type }) => (types.includes(document_type) ? document_type : "unknown")));
  if (present.size < 2 && chosen.length === 0) return [];
  return types.filter((type) => present.has(type) || chosen.includes(type));
}
