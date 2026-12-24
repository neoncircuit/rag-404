# Notes

- Tried: a milder correctness prompt, with "details the notes do not mention are not mistakes" before the scale. The local judge still marked those details down, and two known wrong answers went up to 4. Dropped.
- `judge_completeness` stays for answers without notes (`RAGEvaluator` can be used without a golden set).
- `schema_version` stays 1: fields were only added, and the page reads old files.
