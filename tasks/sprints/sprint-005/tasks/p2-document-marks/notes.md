# Notes

Results and limits: `docs/evaluation.md`, Mixed-up Documents.

Answers counted as mixed up by hand (`measure`, answers of three runs):

| Question | basic off | basic on | full off | full on |
|---|---|---|---|---|
| dragon-victim | 0 | 0 | 1 | 0 |
| dragon-sentence | 0 | 0 | 3 | 0 |
| dragon-why | 2 | 0 | 1 | 0 |
| dragon-confess | 3 | 0 | 3 | 0 |
| dragon-where | 0 | 0 | 3 | 3 |
| dragon-alone | 2 | 0 | 1 | 0 |
| dragon-witness | 2 | 0 | 0 | 0 |
| ng-medicine | 0 | 0 | 3 | 0 |
| siti-medicine | 0 | 0 | 1 | 0 |
| both-operations | 3 | 0 | 0 | 0 |

- Rule for counting: the answer gives a person or an operation a fact that is only in another document. Naming the judge as the accused was not counted (same document).
- The question set was extended once after the first baseline, because most questions fetched one document only. The new legal ones were chosen by the documents that the search returned, not by the answers.
- `dragon-where` was not worked on further: that would be tuning on a measuring question.
