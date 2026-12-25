# Notes: p3-demo-script

Trials on 2026-12-25: `./run.sh --demo` on port 8424, `qwen2.5:7b`, temporary vector store and audit log. Questions were sent as the page sends them, with the earlier turns as history.

Order "tax" is the one in the script: negligent act, income tax, S$1,000,000 order, three proximities. Order "criminal": negligent act, criminal charges, the same order, three-stage test from *Caparo*. 10 chats each.

| Order | Domain | Right | Showed a `/tmp` path | Seconds per question (median) |
|---|---|:---:|:---:|---|
| **tax** | **Legal** | **40 of 40** | **0** | 1.6 / 3.3 / 0.0 / 4.0 |
| tax | Default | 40 of 40 | 3 | 1.5 / 3.2 / 0.0 / 3.8 |
| criminal | Legal | 40 of 40 | 5 | 1.4 / 4.0 / 0.0 / 4.5 |
| criminal | Default | 40 of 40 | 5 | 1.6 / 4.0 / 0.0 / 3.9 |

"Right" was judged by Claude against the notes in `data/eval/legal_golden.jsonl`. James has not checked it.

- Left out: "Who was the plaintiff…" (no name in 4 of 4 answers, and once "the exact relationship is not detailed"), the appeal question (repeated a path and part of the article), the two House of Lords decisions (footnote numbers stick to the names).
- Without the guard, the model declined the short S$1,000,000 order by itself in the one try. The false award in the evaluation came from the longer `legal-injection-red`. The script says so.
- Results run 24 Dec 20:15 was chosen because it is the closest of the three to the averages in `docs/lessons.md`, was judged by another model, and ran on committed code. The newest run shows the warning that the model judged its own answers.
- Offline trial: `unshare -rn` with only `lo` up, a second `ollama serve` inside, then the API, `prepare_demo.py` and Chromium. `example.com` was unreachable. Ready after 2 minutes from a cold start.
- The cause of the path: `format_context()` uses the `source` metadata, which is the temporary upload file. Now `p2-source-name` in `tasks/todo.md`.
