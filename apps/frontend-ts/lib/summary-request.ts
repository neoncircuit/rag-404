const POLITE_START = /^(?:(?:please|can you|could you|would you|will you|i (?:want|need|would like)|i'd like)\b[\s,]*)+/;
const EXTRAS = /(?:[\s,]+(?:please|for me|briefly|in (?:short|brief|detail|\w+(?: short)? (?:words|sentences|lines|points|paragraphs))))+$/;
const SUMMARY_OF = /^(?:summari[sz]e|sum up|(?:(?:give|write|show|provide|make)(?: me)?(?: with)? )?(?:an? |the )?(?:\w+ )?(?:summary|overview|gist)(?: (?:of|for)\b)?|tl;?dr)(?:\s+(.*))?$/;
const ABOUT = /^what(?:'s| is) (.+?)(?: all)? about$/;
const WHOLE = /^(?:(?:the|this|that|my|whole|entire|full|complete|uploaded|attached|court|law) )*(?:case|document|doc|file|pdf|article|paper|judge?ment|decision|report|contract|agreement|study|guideline|act|text|everything|it|this|that)$/;
const FILE_NAME = /^\S.*\.(?:pdf|txt|md|docx)$/;
const CASE_NAME = /^(?:the |this )?(?:(?:case|judge?ment) )?(?:of |in )?([\w'.&()-]+(?: [\w'.&()-]+){0,7}) vs?\.? \S/;
const PART_OF_IT = /\b(?:in|of|on|about|from|what|how|why|test|rule)\b/;

/**
 * Whether a question asks for a summary of a whole document. The search finds single passages and cannot give one.
 * A summary of one topic is a normal question. The user can ask anyway, so a mistake here costs one click.
 *
 * @param question - The question as typed.
 */
export function asksForSummary(question: string): boolean {
  const plain = question.toLowerCase().replace(/’/g, "'").replace(/\s+/g, " ").replace(/[\s.?!]+$/, "").trim();
  const request = plain.replace(POLITE_START, "").replace(EXTRAS, "");
  const summary = SUMMARY_OF.exec(request);
  if (summary && summary[1] === undefined) return true;
  const target = summary?.[1] ?? ABOUT.exec(request)?.[1];
  if (target === undefined) return false;
  if (WHOLE.test(target) || FILE_NAME.test(target)) return true;
  const party = CASE_NAME.exec(target)?.[1];
  return party !== undefined && !PART_OF_IT.test(party);
}
