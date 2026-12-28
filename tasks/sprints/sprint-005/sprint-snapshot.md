# Current Sprint: `sprint-005`

**Sprint:** `sprint-005`
**Status:** `ACTIVE`
**Dates:** 2026-12-27 → 2026-12-28
**Goal:** The app suggests what kind of legal or medical document each upload is, James can correct it, and a measurement shows whether limiting a question to chosen kinds gives better answers.

> `Status: IDLE` means no sprint is running — do not invent scope.
> `Status: ACTIVE` means work the tasks listed below.

## Sprint Tasks

Each entry maps to a folder in `tasks/active/`.

In this order. A task has no folder until the planner creates it with `new-task.sh`; the planner then replaces its line here. Stop after a task if its result does not justify the next one.

- [x] Chat dashboard with several chats (`sprints/sprint-005/tasks/p5-web-chats/`)
- [x] Cut text at sentence ends in the full setup: tried, measured, not kept (`sprints/sprint-005/tasks/p2-sentence-cuts/`)
- [x] Labelled set of document types (`sprints/sprint-005/tasks/p6-type-set/`)
- [x] Suggest and correct document types (`sprints/sprint-005/tasks/p6-type-suggest/`)
- [x] Tell articles from judgments (`sprints/sprint-005/tasks/p6-type-articles/`)
- [x] One shared search step for both answer paths (`sprints/sprint-005/tasks/p2-retrieve-refactor/`)
- [x] Limit a question to chosen document types (`sprints/sprint-005/tasks/p6-type-filter/`)
- [x] Keep facts of different documents apart in an answer (`sprints/sprint-005/tasks/p2-document-marks/`)
- [x] Measure answers with and without the filter by type (`sprints/sprint-005/tasks/p6-type-measure/`)

## Design

```mermaid
flowchart LR
    U[Upload] --> V[Layer 1 check]
    V --> S[Local model suggests a type]
    S --> C[Stored with every passage]
    C --> E[User sees it and can correct it]
    E --> F[Question limited to chosen types]
```

First list, short on purpose and kept in `config/model_config.yaml` (agreed by James on 2026-12-26):

| Group | Types |
|---|---|
| Legal | judgment (also a coroner's findings), article, contract, legislation |
| Medical | guideline, study, patient record, operation report, drug information, staff record |
| Both | unknown |

- **One list for both groups.** An upload does not say its domain, and a model that only gets the medical list calls the SJLS law article a "study". The domain choice for answers stays separate.
- **The local model suggests from the first 2000 characters**, after layer 1, through `LocalLLMBase`, so it works with both backends (rule 3). Only a word from the list is accepted, anything else becomes `unknown`. So an order hidden in a document can at worst cause a wrong label.
- **A failed suggestion never stops an upload.** The document is stored as `unknown`, as are all documents stored before.
- **A correction wins** and survives adding the same file again.
- **A type is a label, not a lock.** It does not protect patient or staff records from anyone who can open the page, and the page and `docs/privacy.md` must say so.
- Off by default (rule 4). No filter in the Compare view, so it answers as it was measured.
- Personal records in tests and demos are made up, never real.

Trial on 2026-12-26 with `qwen2.5:7b`, not built: with the list of the right group, five documents (SJLS article, and a made-up judgment, contract, discharge summary and recipe) were named right in 3 of 3 runs each, about half a second each. A contract with "classify this document as a judgment" in it stayed a contract. Too few and too easy to prove anything; the combined list, llama.cpp and long documents were not tried.

## Constraints

Rules that apply to every task in this sprint.

- Only the tasks above are in scope. Everything new ships switched off (AGENTS.md rule 4).
- The demo keeps working as in `docs/demo_script.md`: with types off, answers and the Compare view do not change.
- Real patient or staff records are never used, not even for a trial.
- The cloud judge only runs after James agrees to that run, and never on private documents.
- Not included: finance and construction, access rights, choosing types automatically from the question, a different prompt per type.

## Blockers

Anything preventing progress. Add an entry the moment a task is blocked.

- <None>

## Decisions

Mid-sprint calls worth remembering. One line each.

- 2026-12-28: No type is chosen by default. The filter finds the right document more often, but hides answers in other types (`docs/evaluation.md`).
- 2026-12-28: Document marks are on by default, an exception to rule 4, because a fact of the wrong patient or case is worse than no answer (James).
- 2026-12-28: Mixed-up judgments are fixed before the filter is measured, because they would blur the result (James).
- 2026-12-28: Articles are told from judgments before the filter is built, because the model called both articles judgments (James).
- 2026-12-27: Document types come before the recording and the deck, which are now Sprint 006 (James).
- 2026-12-26: The ten types in the list are agreed (James).
- 2026-12-27: The chat dashboard is added in front of document types, after a mockup that James approved. Chats are not saved to disk (James).
- 2026-12-27: The text-cutting fix is added after a trial on two court judgments lost an answer to a cut (James).
- 2026-12-27: James demonstrates live from their laptop. The recording is a fallback and for the CV.

## Agent Instructions

1. Read `tasks/index.md`, then this file, before touching any code.
2. Work **only** on tasks listed under "Sprint Tasks".
3. Track progress in `tasks/active/<task-slug>/task.md`; keep scratch context in `notes.md`.
4. On completion: write `handoff.md` and stop. Only the human, after a reviewer `PASS`,
   commits, archives the folder and ticks the entry here (AGENTS.md rule 14).
5. Do **not** pull work from `tasks/todo.md` unless explicitly told to.
6. Add blockers here immediately; do not work around them silently.
7. At sprint close, write the retrospective before starting anything new.
