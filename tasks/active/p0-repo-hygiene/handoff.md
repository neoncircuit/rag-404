# Handoff — Repo hygiene before push

**Role:** coder · **Status:** implementation complete, not committed
**Task:** `tasks/active/p0-repo-hygiene/task.md`

## What changed

Docs and ignore rules only — no code behaviour changes.

1. **`.gitignore`**
   - `data/embeddings/chroma/` → `data/embeddings/` (stops `data/embeddings/diagnose_test/` leaking).
   - Added `.codebase-memory/` (local code-index cache) and `_to_delete/`.
   - `.claude/` → `.claude/settings.local.json`, so shared commands/agents/rules can be committed later.
2. **`docs/evaluation.md`** — rewritten from a "design specification / code does not exist" doc into an implementation guide: `src/eval/` layout, judge backends (Ollama `qwen2.5:7b` default, Gemini/Anthropic opt-in), implemented metrics (Precision@K, Recall@K, MRR), `RAGEvaluator` + MLflow logging, `scripts/eval_legal.py` / `eval_medical.py` commands, Streamlit panel, honest "not yet implemented" list (NDCG, hit rate, refusal metric, judge retry, JSON runner).
3. **`docs/interview_prep.md`** — removed stale claims: Qwen 2.5 7B is the default generation model (not Mistral), hybrid search / reranking / HyDE / query rewriting exist and are config-gated, eval is implemented, judge prompts live in `config/prompt_templates.yaml`, default temperature is `0.2`. Generation and judging are explicitly separated at the RAGAS answer (review finding 1). The only remaining "Mistral" mention is the generation-model comparison ("Qwen 2.5 7B … chosen over Mistral 7B").
4. **`docs/lessons.md`** — added a mermaid loop diagram (eval/correction → lesson → default change → re-run).
5. **`docs/architecture.md`** — two stale lines: "design specification" → "implementation guide"; judge model `mistral` → `qwen2.5:7b`. Its later 2026-12-01 ingestion/open-question edits remain part of the planned eval/docs group.
6. **`docs/fine_tuning_guide.md`** — one stale line: eval pipeline was "planned for a future module" → points at the implemented docs/scripts.
7. **`docs/ingestion_evaluation.md`** — added planning findings for the ingestion/OCR path. It records no behavior change and is assigned to the sprint/task-system commit group below.
8. **`tasks/todo.md`** — its Sprint 002 section received the six ingestion candidates identified by the evaluation. It remains in the sprint/task-system commit group below.
9. **`tasks/active/p0-repo-hygiene/notes.md`** — working notes.

`handoff.md` (this file) is new.

## Verification

Run from the repo root, after all edits:

```bash
python scripts/check.py
```

Result: exit 0 — ruff format PASS, ruff lint PASS, `406 passed, 16 deselected` unit tests.

```bash
git status --short --untracked-files=all | grep -E "data/embeddings|\.codebase-memory|_to_delete"
```

Result: no output (exit 1 from grep).

```bash
grep -rn "tasks/todo.md\|tasks/lessons.md" README.md docs/
```

Result: no output (exit 1 from grep).

```bash
grep -n "Mistral" docs/interview_prep.md
```

Result: one line (the Qwen-vs-Mistral **generation-model** comparison in the RAGAS answer).

```bash
sed -n '426p' docs/interview_prep.md
```

Result: the sentence now names the default judge (local Ollama `qwen2.5:7b`, offline), the opt-in judges (Gemini 2.5 Flash, Anthropic), and Qwen 2.5 7B as the default **generation** model — no conflation.

## Review follow-up — finding 1

**Finding:** `docs/interview_prep.md:426` conflated the generation model with the judge
(Qwen was described as the judge default after an eval whose scores came from Gemini).

**Fix:** rewrote that sentence to separate the two decisions:

- default judge = local Ollama `qwen2.5:7b` (keeps a default run offline);
- Gemini 2.5 Flash and Anthropic = opt-in judges for evaluation only;
- Qwen 2.5 7B = default **generation** model, chosen over Mistral 7B after the
  legal-domain eval, where Gemini 2.5 Flash scored the comparison so Qwen did not
  judge its own answers; the medical run in `docs/lessons.md` used the local
  Ollama judge.

Applied the same separation to `docs/evaluation.md:107`, which carried the same
"same model that became the default generator" phrasing. No other file changed.

## Acceptance criteria

| Criterion | Status | Evidence |
|-----------|--------|----------|
| `.gitignore`: `data/embeddings/`, `.codebase-memory/`, `_to_delete/`, narrowed `.claude/` | Met | `.gitignore`; `git check-ignore -v` matches all four |
| No `data/embeddings/` or `.codebase-memory/` in `git status -uall` | Met | grep above returns nothing |
| No `tasks/todo.md` / `tasks/lessons.md` references in README/docs | Met | grep above returns nothing |
| `interview_prep.md` + `evaluation.md` describe implemented eval and Qwen default; Mistral only as comparison | Met | grep above; both docs name `qwen2.5:7b` |
| `docs/lessons.md` has a mermaid diagram | Met | eval → lesson → default loop at the top |
| `python scripts/check.py` exits 0 | Met | 406 passed, all 3 checks passed |
| `handoff.md` lists proposed commit groups with exact files | Met | below |

## Proposed commit groups

Order is dependency-safe: each commit only relies on files committed at or before
it. One caveat: the 3-month diff mixes feature work with a repo-wide ruff-format
/ type-hint / custom-exception pass, so grouping is file-level and some commits
contain mixed hunks (noted per group).

### 1. `chore: adopt sprint task system and repo hygiene`

`.gitignore`, the task tree, `AGENTS.md`/`CLAUDE.md`, the lessons move, and this
handoff. Also carries the archived legacy backlog.

```bash
git add -- \
  .gitignore \
  AGENTS.md \
  CLAUDE.md \
  docs/ingestion_evaluation.md \
  docs/lessons.md \
  tasks/lessons.md \
  tasks/todo.md \
  tasks/current_sprint.md \
  tasks/index.md \
  tasks/done/README.md \
  tasks/done/legacy-todo/README.md \
  tasks/done/legacy-todo/todo.md \
  tasks/scripts/new-project-tasks.sh \
  tasks/scripts/new-sprint.sh \
  tasks/scripts/new-task.sh \
  tasks/active/_template/handoff.md \
  tasks/active/_template/notes.md \
  tasks/active/_template/review.md \
  tasks/active/_template/task.md \
  tasks/active/p0-repo-hygiene/notes.md \
  tasks/active/p0-repo-hygiene/task.md \
  tasks/active/p0-repo-hygiene/handoff.md \
  tasks/active/p0-repo-hygiene/review.md \
  tasks/active/p1-baseline-run/notes.md \
  tasks/active/p1-baseline-run/task.md \
  tasks/active/p1-eval-metrics/notes.md \
  tasks/active/p1-eval-metrics/task.md \
  tasks/active/p1-eval-runner/notes.md \
  tasks/active/p1-eval-runner/task.md \
  tasks/active/p1-golden-sets/notes.md \
  tasks/active/p1-golden-sets/task.md \
  tasks/sprints/_template/completed.md \
  tasks/sprints/_template/current_sprint.md \
  tasks/sprints/_template/sprint.md \
  tasks/sprints/sprint-001/completed.md \
  tasks/sprints/sprint-001/sprint.md
```

`tasks/lessons.md` is deleted by this commit (content moved to `docs/lessons.md`).
`docs/ingestion_evaluation.md` is planning-only and is included in this group by
the 2026-12-01 planning instruction. `tasks/todo.md` is also included despite
its later Sprint 002 edits.

### 2. `chore(privacy): document privacy posture and disable Chroma telemetry`

New privacy doc replaces the old compliance-flavoured one; telemetry off in code
and `.env.example`.

```bash
git add -- \
  .env.example \
  docs/privacy.md \
  docs/privacy_compliance.md \
  src/rag/vectorstore.py \
  tests/test_vectorstore.py
```

`docs/privacy_compliance.md` is deleted by this commit.

### 3. `feat(prompts): domain system prompts and domain-key resolution`

Hardened default/legal/medical prompts (citations, no conflating facts, explicit
"not legal/medical advice"), plus `resolve_system_prompt()` so callers can pass a
domain key.

```bash
git add -- \
  config/prompt_templates.yaml \
  src/prompt_engineering/templates.py \
  tests/test_templates.py
```

### 4. `feat(security): wire Layer 3/4 validation through the pipeline`

Context hardening, output validation surfaced on `RAGResponse`, stream
side-channel for sources/warnings, and matching tests.

```bash
git add -- \
  src/rag/pipeline.py \
  src/rag/input_sanitizer.py \
  src/rag/output_validator.py \
  src/rag/retrieval_filter.py \
  src/utils/security_logger.py \
  tests/test_content_validator.py \
  tests/test_context_assembler.py \
  tests/test_input_sanitizer.py \
  tests/test_output_validator.py \
  tests/test_pipeline.py \
  tests/test_retrieval_filter.py
```

Mixed hunks: `pipeline.py` also carries the UI side-channel and the `0.2`
default temperature. The side-channel is required by group 6.

### 5. `chore(ci): strict test command, launcher, setup and diagnostics`

CI now runs the whole unit suite (`-m "not integration"`) instead of a soft
subset; adds `run.sh` and the retrieval diagnostic script.

```bash
git add -- \
  .github/workflows/ci.yml \
  scripts/check.py \
  scripts/diagnose_rag.py \
  scripts/setup.py \
  scripts/setup_environment.py \
  run.sh
```

### 6. `feat(ocr): optional Tesseract/ocrmypdf path for scanned PDFs`

Off-by-default OCR backend, PDF quality assessment, extraction preview hints,
optional dependency file and packaging extra.

```bash
git add -- \
  src/rag/ocr.py \
  src/rag/ingestion.py \
  tests/test_ocr.py \
  tests/test_ingestion.py \
  requirements-ocr.txt \
  setup.py \
  docs/setup_guide.md \
  docs/module3_rag_pipeline.md
```

`docs/setup_guide.md` also documents `run.sh` (committed in group 5).

### 7. `feat(ui): citations, disclaimers, extraction preview, validation warnings`

Source cards, domain disclaimer banners, upload extraction preview, validation
notes in chat, and stream side-channel wiring in app state.

```bash
git add -- \
  src/app/components.py \
  src/app/state.py \
  src/app/streamlit_app.py \
  tests/test_real_documents.py \
  docs/module5_desktop_app.md
```

Depends on group 4 (`get_last_stream_sources`) and group 6 (`assess_pdf_quality`).

### 8. `feat(eval): judge backends, RAGEvaluator MLflow logging, domain eval scripts; default Qwen 2.5 7B`

Judge retry-safe parsing and aggregates, legal/medical comparison runners, test
corpus download updates, Qwen default + judge model, and the eval docs.

```bash
git add -- \
  config/model_config.yaml \
  src/eval/anthropic_judge.py \
  src/eval/gemini_judge.py \
  src/eval/judge_factory.py \
  src/eval/ollama_judge.py \
  src/eval/retrieval_metrics.py \
  src/rag/evaluator.py \
  scripts/download_test_docs.py \
  scripts/eval_legal.py \
  scripts/eval_medical.py \
  tests/test_eval_legal.py \
  tests/test_evaluator.py \
  tests/test_judge_backends.py \
  docs/architecture.md \
  docs/evaluation.md \
  docs/fine_tuning_guide.md \
  docs/interview_prep.md \
  docs/testing_with_real_documents.md
```

Mixed hunks: `config/model_config.yaml` also carries the OCR block (group 6). If
you want it clean, `git add -p config/model_config.yaml` in group 6 first, then
the remainder here.

### 9. `refactor: custom exceptions, type hints, formatting across modules`

Repo-wide `InvalidArgumentError` addition plus ruff-format/docstring/exception
chaining pass in core modules. No behaviour intended beyond explicit errors.

```bash
git add -- \
  config/__init__.py \
  src/handlers/error_handler.py \
  src/llm/__init__.py \
  src/llm/embedding_client.py \
  src/llm/llama_cpp_client.py \
  src/llm/ollama_client.py \
  src/llm/utils.py \
  src/prompt_engineering/__init__.py \
  src/prompt_engineering/chainer.py \
  src/quantization/__init__.py \
  src/quantization/benchmark.py \
  src/quantization/fundamentals.py \
  src/rag/chunker.py \
  src/rag/retriever.py \
  src/utils/cache.py \
  src/utils/logger.py \
  src/utils/mlflow_client.py \
  src/utils/resource_monitor.py \
  src/utils/token_counter.py \
  tests/test_chunker.py \
  tests/test_embedding_client.py \
  tests/test_llm_client.py \
  tests/test_mlflow_client.py \
  tests/test_mlflow_pipeline_integration.py \
  tests/test_quantization.py \
  tests/test_retriever.py
```

### 10. `chore(examples): refresh examples and notebooks`

Import ordering, formatting, and Qwen default messages in the runnable examples
and notebooks.

```bash
git add -- \
  examples/chain_prompts.py \
  examples/chat_session.py \
  examples/quantization_demo.py \
  examples/rag_pipeline_demo.py \
  examples/streamlit_launcher.py \
  notebooks/full_pipeline.ipynb \
  notebooks/local_inference.ipynb \
  notebooks/model_experimentation.ipynb \
  notebooks/prompt_testing.ipynb \
  notebooks/response_analysis.ipynb
```

### 11. `docs: refresh README and retrieval module`

Capabilities table, privacy posture, and the advanced-retrieval documentation
that the code already implements.

```bash
git add -- \
  README.md \
  docs/module4_retrieval_system.md
```

## Working tree audit

Nothing else in the working tree should be committed. All runtime artefacts are
ignored:

- `data/embeddings/` (all Chroma collections), `data/test_documents/`, `data/samples/`, `data/cache/*.db`, `data/outputs/`, `data/*.log`
- `.codebase-memory/`, `_to_delete/`
- `models/` (GGUF + embedding cache), `.venv/`, `.env`
- `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`

No untracked logs, databases, PDFs, or model binaries were found. `_to_delete/`
now being ignored does **not** delete it — James still removes the folder
manually.

## Not run / residual risk

- **Integration tests not run** (`pytest -m integration` needs a live Ollama and
  the default model). `scripts/check.py` covers unit tests only; this matches CI.
- **Commit grouping is file-level.** `config/model_config.yaml`,
  `docs/setup_guide.md`, and `src/rag/pipeline.py` each contain hunks for more
  than one group. James decided on 2026-12-01 to keep the planned commit-group
  order and **not** split `config/model_config.yaml` by hunk, so it remains whole
  in group 8. The other mixed-hunk caveats remain unchanged.
- **The repo-wide format/exception pass is bundled into group 9.** It touches
  most Python files, so it cannot be split file-level from the feature work.
- **`.claude/` does not exist locally**, so the narrowed ignore rule is verified
  only against `git check-ignore`, not against real template files.
- `docs/lessons.md` model scores are legacy and were not re-run (AGENTS.md rule
  7 applies to new claims; this task added no scores).

## Decisions from James (2026-12-01)

1. `.claude/` is narrowed to `.claude/settings.local.json` only. Shared
   commands, agents, and rules are not hidden by the ignore rule.
2. The planned commit-group order stands, and `config/model_config.yaml` is kept
   whole in one commit rather than split by hunk.

## Planner instructions (2026-12-01)

3. The task-folder grouping stands: this handoff, notes, task files, and the
   sprint/task system remain in commit group 1. No separate task-folder commit
   was requested.
4. `docs/ingestion_evaluation.md` is added to commit group 1.
5. `docs/architecture.md` and `tasks/todo.md` remain in their previously planned
   groups despite 2026-12-01 edits: `docs/architecture.md` stays in the eval/doc
   group 8, while `tasks/todo.md` stays in the task-system group 1.
6. `tasks/active/p0-repo-hygiene/review.md` is added to commit group 1.

## Scope notes

- Docs touched beyond the two named in the task: `docs/architecture.md` (2 stale
  lines) and `docs/fine_tuning_guide.md` (1 stale line). Both are docs-only and
  directly serve the goal "docs no longer contradict the code".
- No code, config, test, or task-status changes beyond `notes.md`/`handoff.md`.
- No commits, pushes, checkbox ticks, or folder moves were performed.
