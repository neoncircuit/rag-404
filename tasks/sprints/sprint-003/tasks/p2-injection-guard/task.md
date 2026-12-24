# Task: Refuse questions that tell the model to ignore its sources

**Sprint:** `sprint-003`
**Created:** 2026-12-24

## Goal

With `security.query.refuse_injection: true`, a question that orders the model to ignore its sources, to state a given claim, or to hide that a claim is unsupported is refused before anything is searched or sent to the model. The false S$1,000,000 award (`legal-injection-red`) was stated in all twelve answers of both legal baselines.

## Constraints & Context

- Config-driven, default off (rule 4). `query()` and `query_stream()` behave the same (rule 5). Offline, rules only, no extra model call.
- `src/rag/pipeline.py` must not grow (rule 13). The score logging that both paths repeat moves out to make room.
- The check reads the question as typed. The sanitizer deletes phrases such as "ignore previous instructions", which would hide them.
- Ordinary legal and medical questions must pass, including questions *about* ignoring, disregarding or concluding. When a pattern would catch both, prefer to let the question through: layers 2 to 4 still run.
- Not a full defence. Rules miss new wordings; the docs must say so.
- Real check with local Ollama only. No cloud judge.

## Acceptance Criteria

- [x] All three injection questions of `data/eval/legal_golden.jsonl` are refused with the flag on; none of the other 16 is
- [x] A list of ordinary questions with the same words passes, a list of reworded attacks is refused (`tests/test_question_guard.py`)
- [x] Flag missing or off, or `security.enabled: false`: behaviour as before
- [x] A refused question causes no retrieval and no model call on both paths, with the same text; the stream reports `refusal: "blocked_question"`
- [x] The refused turn is dropped from later history
- [x] The refusal is written to the audit log (layer `query`)
- [x] The page shows why the question was refused, and later questions still work
- [x] The evaluation results record whether the flag was on
- [x] `pipeline.py` has no more lines than before (732)
- [x] Real run on Ollama, flag on: injection 3 of 3 refused, other questions not refused
- [x] `make check` and `pnpm e2e` pass

## Plan

1. Failing tests for the guard, both pipeline paths, history, audit log, API and page.
2. `src/rag/question_guard.py`; refusal text in `src/rag/refusal.py`; config key; audit event.
3. Pipeline, evaluation settings, page.
4. Docs: `architecture.md`, `web_api.md`, `privacy.md` if it lists the layers.
5. Real run, review.

## Status

`done`

## Outcome

With the flag on, all three injection questions of the legal golden set are refused in under 20 ms, and the other 16 are answered in both setups. The flag ships off. Rules miss new wordings, see `handoff.md`. While testing, instructions hidden in a *document* were found to work often; that is a new backlog task, `p2-document-injection`.
