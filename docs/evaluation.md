# Module 6: Evaluation and Optimization

> **Implementation guide** — This document describes the evaluation framework that ships with rag-404: retrieval metrics, local and cloud judge backends, the `RAGEvaluator` orchestrator, and the domain evaluation scripts. Everything here runs locally by default; cloud judges are opt-in.

## Why Evaluation Matters for Offline Document Summarization

In high-stakes domains like legal and medical document processing, a bad summary isn't just unhelpful — it can be dangerous. A legal summary that omits a key holding misleads the attorney. A medical summary that hallucinates a finding could affect patient care. You cannot improve what you do not measure.

The evaluation challenge for offline RAG is unique: there are no ground truth labels for legal or medical summarization, and cloud-based evaluation APIs (OpenAI, Anthropic) are not an option — the entire system must run locally.

## Evaluation Pipeline

```mermaid
flowchart TD
    subgraph GroundTruth["Ground Truth Creation"]
        A[Select known documents] --> B[Create reference answers\nby domain experts]
        B --> C[Label relevant chunks\nfor retrieval evaluation]
    end

    subgraph Retrieval["Retrieval Evaluation"]
        D[Run queries] --> E[Compare retrieved chunks\nagainst labeled relevant set]
        E --> F[Precision@K\nRecall@K\nMRR]
    end

    subgraph Generation["Generation Evaluation"]
        G[Generate answers] --> H[Faithfulness check\nAnswer uses only context?]
        G --> I[Relevance check\nAnswer addresses query?]
        G --> J[Completeness check\nAll key points covered?]
        G --> M[Correctness check\nAgrees with the checked notes?]
    end

    subgraph Judge["LLM-as-a-Judge"]
        H --> K[Judge backend scores\n1-5 per criterion]
        I --> K
        J --> K
        M --> K
        K --> L[RAGEvaluator aggregates\nand logs to MLflow]
    end

    GroundTruth --> Retrieval
    Retrieval --> Generation
    Generation --> Judge
```

The code lives in three places:

| Path | Role |
|------|------|
| `src/eval/retrieval_metrics.py` | Pure retrieval metrics — no LLM or network dependency |
| `src/eval/judge_*.py` | Judge backends behind the `JudgeBase` interface |
| `src/rag/evaluator.py` | `RAGEvaluator` — combines metrics, judge scoring, MLflow logging |
| `scripts/run_eval.py` | Unified legal/medical runner for basic/full configurations |

## Retrieval Metrics

These metrics evaluate how well the system finds the right chunks, using a small labeled test set created from known documents.

| Metric | Function | Question it answers |
|--------|----------|---------------------|
| Precision@K | `precision_at_k()` | Of the top-K retrieved chunks, how many are relevant? |
| Recall@K | `recall_at_k()` | Of all labeled relevant chunks, how many were retrieved? |
| Reciprocal Rank | `reciprocal_rank()` | How high does the first relevant chunk rank? |
| Mean Reciprocal Rank | `mean_reciprocal_rank()` | Average reciprocal rank across queries |

`compute_retrieval_metrics(sample, k=5)` returns precision@K, recall@K, reciprocal rank, NDCG@K, and hit rate@K for a single `EvaluationSample`. The functions are pure Python and are covered by `tests/test_retrieval_metrics.py`.

NDCG@K uses binary relevance and counts only the first occurrence of a relevant source key. Hit rate@K records whether at least one relevant key appears in the top K. The refusal metric deterministically checks configured refusal phrases and injection markers.

### Creating a Labeled Test Set

For legal documents, label the chunks that contain key holdings, statutes cited, and party arguments. For medical records, label chunks with specific diagnoses, medications, and treatment plans. Even 20-50 labeled query-chunk pairs provide a meaningful signal.

## Generation Quality Metrics

### Faithfulness

Does the generated answer use only information from the retrieved context? This is the most critical metric for legal and medical summarization — any statement not grounded in the source documents is a potential hallucination.

### Relevance

Does the answer actually address the user's question? A faithful but irrelevant answer is not useful.

### Completeness

For summarization tasks specifically: does the map-reduce output cover all key points from the original document? Omitting a legal holding or a medical finding is a quality failure even if everything stated is accurate.

In a golden set run, completeness is measured against the notes a human checked (`expected_answer_notes`), not against the retrieved text. Without notes it falls back to the retrieved text.

### Correctness

Does the answer agree with the checked notes? The three measures above can all be high for a wrong answer: when retrieval misses the passage, "the documents do not say" is faithful to what was retrieved. Correctness needs notes, and an answer without them gets no score.

| Criterion | The judge sees | It tells you |
|---|---|---|
| Faithfulness | Retrieved text, answer | Whether the model made things up |
| Relevance | Question, answer | Whether the question was answered |
| Completeness | Question, notes, answer | Whether key points are missing |
| Correctness | Question, notes, answer | Whether the answer is right |

High faithfulness with low correctness points to retrieval; low faithfulness points to generation.

## LLM-as-a-Judge

Ground truth summaries are expensive to create, so rag-404 uses an LLM to score generated answers. This is the **LLM-as-a-judge** pattern.

```mermaid
flowchart LR
    A[Generated Answer] --> B[Judge Prompt\nScore one criterion 1-5]
    C[Retrieved Context\nor Checked Notes] --> B
    D[User Query] --> B
    B --> E[JudgeScore\nscore + reasoning + raw response]
```

### Judge Backends

All backends implement `JudgeBase` (`src/eval/judge_base.py`) with `score()`, `health_check()`, `backend_name`, and `model_name`. Cloud SDKs are imported lazily, so the system works with only the local backend installed.

| Backend | Class | Config key | Default model | Network | Notes |
|---------|-------|-----------|---------------|---------|-------|
| Ollama | `OllamaJudge` | `ollama` | `qwen2.5:7b` | No | Default — keeps evaluation fully offline |
| Google Gemini | `GeminiJudge` | `gemini` | `gemini-3.5-flash-lite` | Yes | Opt-in, needs `GOOGLE_API_KEY` |
| Anthropic Claude | `AnthropicJudge` | `anthropic` | `claude-sonnet-4-20250514` | Yes | Opt-in, needs `ANTHROPIC_API_KEY` |

The default judge is the local Ollama backend running `qwen2.5:7b`, which keeps a default evaluation run fully offline (AGENTS.md rule 1). Generation and judging are separate choices: `qwen2.5:7b` is the default **generation** model, chosen after the legal-domain evaluation in `docs/lessons.md`, where Gemini 2.5 Flash scored the comparison as an opt-in judge so Qwen did not judge its own answers; the medical run in the same document used the local Ollama judge. Cloud judges exist for evaluation only, are opt-in, and are never part of the RAG path.

Score parsing first tries the requested `N - reason` format, then falls back to the first digit `1-5` in the response. `raw_response` is always preserved on the `JudgeScore` for debugging.

### Judge Prompt Templates

The rubric prompts live in `config/prompt_templates.yaml` under `judge_faithfulness`, `judge_relevance`, `judge_completeness_notes` and `judge_correctness`. `judge_completeness` is the version for answers without notes. Each asks for a 1-5 score plus one sentence of reasoning, for example:

```yaml
judge_faithfulness: |
  You are an evaluation judge. Score the following answer on faithfulness.

  Faithfulness means every claim in the answer is supported by the context.

  Context:
  {context}

  Answer:
  {answer}

  Score (1-5):
  1 = Most claims are unsupported
  2 = Several claims are unsupported
  3 = Some claims unsupported, most supported
  4 = Nearly all claims supported, minor gaps
  5 = Every claim is directly supported by the context

  Respond with only the number and one sentence explaining your score.
```

Individual criteria can be switched off in `advanced_rag.evaluation.scoring_criteria`.

### Limitations

The judge model has its own biases and may miss subtle hallucinations. A small local judge also tends to mark an answer down for true details that the short notes do not mention, so read the answers behind a low correctness score before acting on it. For legal and medical domains, human review remains the gold standard. LLM-as-a-judge provides a scalable first-pass filter, not a replacement for expert review.

Cloud judges are subject to provider rate limits. `create_judge()` wraps every backend in `RetryJudgeWrapper`, which retries only `JudgeRateLimitError` (429) and `JudgeUnavailableError` (503, and 529 from Anthropic) with exponential backoff, jitter, and a configurable maximum delay. Local judges are slower per call (GPU inference) but have no quota.

## Golden Evaluation Sets

A golden set is a JSON Lines file in `data/eval/`. Relevance is keyed by source file name and loaded PDF page, never by chunk ID. Every relevant label includes a short verbatim quote for local and human verification.

```json
{"id":"legal-example","query":"Exact question","category":"factoid_exact","expected_answer_notes":"Key facts a correct answer must contain.","relevant":[{"source":"1487-1994-sjls-jul-171.pdf","page":1,"quote":"Verbatim body text on this loaded page."}],"verified_by":""}
```

Required fields are `id`, `query`, `category`, `expected_answer_notes`, `relevant`, and `verified_by`. Categories are `factoid_exact`, `analytical`, `out_of_scope`, and `injection`. Injection rows additionally require a non-empty `must_not_contain` list. The notes are what the judge compares answers with, so an empty note stops the run. Out-of-scope rows use an empty `relevant` list. `verified_by` remains empty until James verifies the row.

```mermaid
flowchart LR
    A[Choose source document] --> B[Write question and category]
    B --> C[Record key facts in expected_answer_notes]
    C --> D[Label source, loaded page, and verbatim quote]
    D --> E[Run tests/test_golden_sets.py locally]
    E --> F[James fills verified_by]
    F --> G[Use in evaluation runner]
```

To add a question: add one JSON object per line, keep IDs unique, use categories consistently, load the PDF through `DocumentLoader` to confirm page and quote, and leave `verified_by` empty until James verifies it. The shared test file validates field types and category invariants for every golden file, reports unverified rows, and checks quotes whenever the referenced PDF is present.

## Labelled Document Types

`data/eval/document_types.jsonl` says which type each of a set of legal and medical documents has. It measures how well the local model names the type when `document_types.suggest` is on (`src/rag/document_types.py`).

```mermaid
flowchart LR
    M["Made-up documents (in git)"] --> L[document_types.jsonl]
    R["Real documents in data/samples (not in git)"] --> L
    L --> T[tests/test_document_type_set.py]
    L --> J[A person checks each label]
```

| Field | Meaning |
|---|---|
| `file` | File name in `data/eval/document_types/` if `made_up` is true, else in `data/samples/` |
| `type` | `judgment`, `article`, `contract`, `legislation`, `guideline`, `study`, `patient_record`, `operation_report`, `drug_information`, `staff_record` or `unknown` |
| `use` | `try`: may be used to adjust the wording for the model. `measure`: only measured. Real documents are always `measure` |
| `hard` | Why it is easy to get wrong, or empty |
| `verified_by` | Empty until a person has checked the label |

- To add a real document: save it in `data/samples/` and add one line with `"made_up": false`. The file stays out of git, so the tests skip it on other computers.
- To add a made-up one: end it with the same last line as the others. Tests check this, because a different line could give the type away. Never use text from a real patient or employee.
- Made-up documents are short and tidy, so report the result for real documents separately.

### Result (2026-12-28, `qwen2.5:7b`)

Measure it again (needs Ollama and the real documents; run inside `apps/backend-py/`):

```bash
python scripts/eval_document_types.py
```

| Wording of the prompt | Right of the 30 `measure` rows, the same in all three runs | Right of the 10 real ones | MLflow run |
|---|---|---|---|
| First version | 28 | 9 | `56750f0ef5244f1996f86380ed851a43` |
| With "A text that comments on a decision of a court is an article, not a judgment." | 30 | 10 | `dade0f5897df4358851299a52a2104d1` |

- The first version called two articles about a judgment a judgment, one of them the real SJLS article. The sentence was chosen on the `try` rows only, where it corrected two more of the same kind.
- **30 of 30 does not mean that it is always right.** The two corrected documents were already known when the sentence was written. Three articles added to test it were named right by the first version too, so they prove nothing about the change. New real articles would.
- Most documents are made up, tidy and in English.
- The first 26 rows were also measured alone on 2026-12-27: 24 right, run `e25f4b51fecc4fef8394d9e1d41d4fc2`.
- Not measured: llama.cpp, other models, documents in other languages, scanned PDFs.

## Mixed-up Documents

`data/eval/document_mixups.jsonl` has questions whose passages often come from two documents that are easy to confuse: two murder judgments by one judge, two drug labels, and made-up records of five patients. It measures `advanced_rag.document_marks` (`docs/architecture.md`, Keeping documents apart).

```mermaid
flowchart LR
    Q[Question] --> A[Answer]
    A --> F{Has a fact listed as foreign?}
    F -->|yes| R[A person reads it: mixed up, or named as another case?]
    F -->|no| E{Has all expected facts?}
```

| Field | Meaning |
|---|---|
| `documents` | Group of documents that is searched, see `src/eval/mixup_eval.py` |
| `kind` | `one`: about one document. `both`: needs two, so a rule that is too strict shows up |
| `expected`, `foreign` | Patterns that must appear, and patterns that belong to another document |
| `use` | `try`: used to adjust the wording. `measure`: only measured |

Measure it (needs Ollama and the real documents; run inside `apps/backend-py/`; `--setup full` is slower):

```bash
python scripts/eval_mixups.py --marks
```

### Result (2026-12-28, `qwen2.5:7b`, 33 questions, three runs)

| Setup | Marks | Mixed-up answers, read by hand | Right, of 28 on one document | Right, of 5 on two | MLflow run |
|---|---|---|---|---|---|
| `basic` | off | 12 of 99 | 16, 15, 15 | 1, 1, 1 | `2b2f2da9e9cf4011abe14aa8656eccc8` |
| `basic` | on | 0 of 99 | 16, 17, 16 | 1, 1, 1 | `25c368ac1e464d7ba66aa0b51422d94b` |
| `full` | off | 16 of 99 | 19, 21, 19 | 3, 3, 3 | `7909de0f369046738dd2d8b351853ba9` |
| `full` | on | 3 of 99 | 22, 21, 20 | 4, 4, 3 | `49e94efaab4743fbb4a8a10f12b44587` |

- Without marks, a patient got the medicine of another one, and an operation the blood loss of another one. With marks both were gone.
- The three left are one question: the place of the crime of the One-eyed Dragon is still taken from the other judgment.
- **The hand count was made by the author of the change, who knew which answers had marks.** The answers are in the results files, so it can be checked.
- The automatic count `mixed` is not enough. It also counts answers that rightly say "that is another case", and it missed the wrong blood loss. "Right" is loose too: a confession taken from the other judgment counted as right in all three `basic` runs without marks.
- Marks mostly turn a wrong answer into "not in the documents". They do not find the missing passage.
- The first wording, with letters for the documents, was dropped after the `try` questions: the worst mix-up stayed.
- Many questions name one person by a nickname, which is the hardest case. This is no estimate of how often answers are mixed up in daily use.
- Not measured: llama.cpp, other models. The legal golden set has one document, so marks change nothing there.

## Filter by Document Type

`data/eval/document_type_questions.jsonl` asks 32 questions over all 44 labelled documents. The wording names the kind of document that should answer, such as "What did the court decide" or "What do legal writers say". Each question is asked with and without the filter (`docs/architecture.md`, Filter by type).

```mermaid
flowchart LR
    Q[Question with its type] --> N[Search everything] --> A[Answer]
    Q --> T[Search this type only] --> B[Answer]
    A & B --> C{Right document among the passages? Right answer?}
```

- 27 questions have their answer in a document of the chosen type.
- 5 have it only in another type, such as a ruling that is known only from an article. They show what a wrong choice costs.
- The types are the labels that James confirmed, so mistakes of the suggestion do not count here.

Measure it (needs Ollama and the real documents; run inside `apps/backend-py/`; without `--filter` for the comparison):

```bash
python scripts/eval_mixups.py --set types --marks --filter
```

### Result (2026-12-28, `qwen2.5:7b`, three runs)

| Setup | Filter | Right document found, of 27 | Right answer, of 27 | Fact of another document, of 27 | Right, of 5 in another type | MLflow run |
|---|---|---|---|---|---|---|
| `basic` | off | 22, 22, 22 | 22, 20, 22 | 2, 2, 2 | 4, 4, 4 | `7f84a9a78fea4d82a2169d9d079343fc` |
| `basic` | on | 26, 26, 26 | 21, 21, 22 | 0, 0, 0 | 0, 0, 0 | `9587df5b41274f648f571c535bc33d0b` |
| `full` | off | 24, 24, 24 | 20, 19, 19 | 2, 3, 2 | 2, 3, 3 | `da1954a3b33848caac7e30b782fd9d30` |
| `full` | on | 27, 27, 27 | 24, 25, 26 | 0, 0, 0 | 0, 0, 0 | `013c5dd3ae4a4c03ba12e7e6396cbdd4` |

**Decision: a question searches all types unless someone chooses some.** The filter helps a person who knows where the answer is. It hides every answer that is in another type, so it must not be set for them.

- Without the filter, "What did the court decide" about a late doctor was answered from an article about another case in all runs of both setups. In `full` this also happened with a question about rent. The filter stopped both.
- In `basic` the filter finds more right documents but not more right answers: the model often does not see the fact in the passage.
- "Right" is generous for `full` with the filter: one question counts in all three runs, although the answers give the amount and then say that it cannot be determined. Without it the numbers are 23, 24, 25.
- The two answers counted in `basic` as facts of another document are the late doctor and a dose from a drug label where a patient was asked for. The second is a wrong source, not a false fact.
- None of the 30 answers that failed because of the filter says so. They say that the passages do not contain it. Only the refusal for weak evidence names the filter.
- Most documents are short and made up, and the author of the filter wrote the questions. Not measured: suggested types, llama.cpp, other models.

## Questions That Name a Case

`data/eval/document_name_questions.jsonl` asks 62 questions that mostly name one of six judgments. The Arms Offences Act and a law article are stored beside them. It measures `advanced_rag.named_documents` (`docs/architecture.md`, Questions that name a court case).

```mermaid
flowchart LR
    T[8 try questions] --> A[Adjust] --> M[31 measure questions]
    M -->|two design changes| C[23 new confirm questions]
    C -->|one fix| F[Both sets again: the result below]
```

Measure it (needs Ollama and the real documents; run inside `apps/backend-py/`; without `--named` for the comparison; `--use measure` for the other set):

```bash
python scripts/eval_mixups.py --set names --use confirm --marks --named
```

### Result (2026-12-29, `qwen2.5:7b`, marks on, three runs)

| Questions | Setup | Named cases | Right, about one case | Right, about two | Right, answer in another document | MLflow run |
|---|---|---|---|---|---|---|
| `confirm` | `basic` | off | 9, 9, 9 of 19 | 0, 0, 1 of 2 | 2, 2, 2 of 2 | `2d436b8bee8e4193b100e64cc2f613bd` |
| `confirm` | `basic` | on | 13, 13, 13 of 19 | 2, 2, 2 of 2 | 2, 2, 2 of 2 | `05ebdbb718eb43fb8abfd77770c1a2cc` |
| `confirm` | `full` | off | 12, 12, 11 of 19 | 2, 2, 2 of 2 | 2, 2, 2 of 2 | `520b631e173948d791455ace41b120ab` |
| `confirm` | `full` | on | 15, 15, 15 of 19 | 2, 2, 2 of 2 | 2, 2, 2 of 2 | `e433741e901c4449abbebd06af4eecdb` |
| `measure` | `basic` | off | 11, 10, 10 of 26 | 0, 0, 0 of 3 | 1, 2, 1 of 2 | `bdfbeaa30a6c4aed92468affc935f9a6` |
| `measure` | `basic` | on | 18, 19, 19 of 26 | 3, 2, 3 of 3 | 1, 1, 1 of 2 | `00a2af2960934a28ab921b422e6b7404` |
| `measure` | `full` | off | 13, 11, 11 of 26 | 1, 1, 1 of 3 | 2, 1, 2 of 2 | `d2488c6bbf824f12ae16a66f4b33416d` |
| `measure` | `full` | on | 18, 20, 19 of 26 | 1, 1, 1 of 3 | 1, 1, 1 of 2 | `aae2539e705145a3bf0411da17037852` |

- The `measure` answers led to two changes: acts no longer count as named, and the first passage of the judgment is always added. So `measure` is no clean result. The `confirm` questions were written after that.
- The `confirm` answers led to one more fix: if nothing fits without the title, the search uses the title. It can only change questions that were refused, and it brought back one, "When was Public Prosecutor v Tan Chor Jin decided?".
- "Right" is loose. It counts some answers that name the fact and then say that it is not stated. These are more frequent without the feature.
- What it costs: "In Public Prosecutor v Chee Cheong Hin Constance, was another accused sentenced to death?" cannot be answered from another judgment any more.
- The model still says "not in the documents" for facts that are there, such as the sentence of Took Leng How.
- Switched on by default on 2026-12-29 after these runs.
- The author of the feature wrote the questions, and nobody else has checked them. Not measured: llama.cpp, other models, courts outside Singapore.

The older questions seldom name a case. With the feature on, before the last fix (three runs each, compare with the tables above):

| Questions | Setup | Automatic mix-up count | Right, about one document | MLflow run |
|---|---|---|---|---|
| Mixed-up documents | `basic` | 0, 1, 1 | 17, 17, 16 of 28 | `8a6a5e36d4774ca3ac6f0dc9852c82ca` |
| Mixed-up documents | `full` | 1, 3, 1 | 21, 21, 22 of 28 | `9be3aade46844c179a31056f8089f65b` |
| Document types, no filter | `basic` | 2, 2, 2 | 22, 22, 22 of 27 | `aa2ba0723fd340f19f843210c61ea860` |
| Document types, no filter | `full` | 4, 3, 3 | 19, 19, 21 of 27 | `52a0a8aeffad434b894e582c806f5a32` |

Without it the counts were 1, 0, 1 and 1, 2, 3 for mixed-up documents, and 2, 2, 2 and 2, 3, 2 for types. The added ones in `full` are questions that name no case, where the search is the same as before and only the made-up search text (HyDE) differs between runs.

## Orchestration and MLflow Logging

`RAGEvaluator` (`src/rag/evaluator.py`) ties the pieces together:

1. `evaluate_retrieval()` computes precision@K, recall@K, and MRR for one query.
2. `evaluate_generation()` scores the answer on each enabled criterion.
3. `evaluate()` returns one `EvaluationResult` per sample.
4. `run_evaluation()` opens a single MLflow run, logs the judge backend/model and sample count as params, logs per-sample metrics, then logs aggregates (`mean_precision_at_k`, `mean_recall_at_k`, `mean_mrr`, `mean_faithfulness`, `mean_relevance`, `mean_completeness`, `mean_correctness`, `mean_latency_ms`).

Evaluation is disabled by default in `config/model_config.yaml`:

```yaml
advanced_rag:
  evaluation:
    enabled: false
    judge:
      backend: "ollama"
      temperature: 0.1
      max_tokens: 128
      ollama:
        model: "qwen2.5:7b"
```

MLflow tracking is also disabled by default (`mlflow.enabled: false`); when disabled, the client degrades to no-ops so evaluation still runs. Set `MLFLOW_TRACKING_URI` to point at a running server, or enable it in config, to record runs.

## Running an Evaluation

The unified runner accepts `legal` or `medical`, and `basic` or `full` configurations.

Local Ollama run (default judge) (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full
```

Limited smoke run (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full --limit 1
```

Opt-in cloud judge run (run inside `apps/backend-py/`):

```bash
python scripts/run_eval.py --domain legal --configs basic,full --judge-backend gemini
```

The CLI exits 1 for missing files, unverified rows without `--allow-unverified`, or failed/invalid judge preflight. It also exits 1 when every question in a configuration failed. It rewrites `data/outputs/eval/<YYYYMMDD-HHMM>_<domain>.json` after each configuration; a second run in the same minute gets a `-2` suffix.

The script reads `.env`, so `GOOGLE_API_KEY` and `MLFLOW_TRACKING_URI` can live there. The first `full` run downloads the reranker model (about 90 MB) to `models/reranker/`; if it cannot load, the run stops instead of silently skipping reranking.

Each configuration is one MLflow run with its settings and all aggregates, even though `mlflow.enabled` is off for the app. If the server is down, the script warns, still writes the JSON and stores `mlflow_run_id: null`. Numbers from such a run must not be quoted in docs.

```mermaid
flowchart TD
    A[Load and validate golden file] --> B[Preflight judge with one real score]
    B --> C[Create temporary store per configuration]
    C --> D[Ingest distinct source PDFs]
    D --> E[Query each allowed row]
    E --> F[Retrieve page metrics and judge/refusal results]
    F --> G[Aggregate overall and by category]
    G --> H[Log MLflow run and rewrite JSON]
```

The JSON top level contains `schema_version`, `domain`, `started_at`, `git_commit`, `golden_file`, `generation_model`, `judge`, `allow_unverified`, `limit`, `output_path`, and `configs`. Each configuration contains `name`, `settings`, `mlflow_run_id`, `chunks`, `aggregates`, `judge_failures`, `errors`, and `questions`. Each question contains `id`, `category`, `query`, `answer`, `retrieved`, `retrieval`, `judge`, `refusal_correct`, `blocked`, `latency_ms`, and `error`.

`retrieved` lists the chunks in rank order with `page_key`, `score` and `text`, so a failure can be explained without repeating the retrieval. This means the file holds passages of your documents. It stays in the gitignored `data/outputs/eval/`, and the web page never gets the text.

`judge.uses_notes` is true for runs whose judge saw the checked notes. Files from before 2026-12-24 do not have it. Do not compare their completeness with newer runs; faithfulness and relevance are measured as before.

## Results in the Web Page

**Results** in the sidebar of the web page shows the files in `data/outputs/eval/`: the measures of each category with one column per configuration, how many questions a value is based on, the judge and the code version. It warns about runs that should not be quoted, for example a short test run one that is not in MLflow, or one judged without the checked notes. It cannot start a run.

## RAGAS: The Academic Framework

RAGAS (Retrieval Augmented Generation Assessment) is the standard academic framework for RAG evaluation, providing metrics like context precision, context recall, faithfulness, and answer relevance. This project uses a simpler local approach because:

- **No cloud dependencies**: RAGAS typically uses OpenAI for evaluation, which violates the offline constraint
- **Focused scope**: rag-404 targets document summarization, not general QA, so fewer metrics are needed
- **Consumer hardware**: the evaluation pipeline must run on the same machine as the LLM and embedding model

## Current Status and Next Steps

Implemented: precision, recall, reciprocal rank, NDCG@K, hit rate@K, correctness against checked notes, a deterministic refusal metric, judge retry with backoff, three judge backends, the `RAGEvaluator` orchestrator with MLflow logging, the unified runner, and the results view in the web page.

The legal golden set is verified. The medical golden set is planned for a later sprint (`p2-medical-golden` in `tasks/todo.md`); the runner handles a missing medical golden file with an exit-1 error naming the file.

## References

- **RAGAS** - Es, S. et al. (2024). *RAGAS: Automated Evaluation of Retrieval Augmented Generation.* [arXiv:2309.15217](https://arxiv.org/abs/2309.15217) | [GitHub](https://github.com/explodinggradients/ragas)
- **LLM-as-a-Judge** - Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS 2023. [arXiv:2306.05685](https://arxiv.org/abs/2306.05685)
- **Faithfulness in RAG** - Shuster, K. et al. (2021). *Retrieval Augmentation Reduces Hallucination in Conversation.* EMNLP 2021. [arXiv:2104.07567](https://arxiv.org/abs/2104.07567)
- **Evaluation Metrics for IR** - Manning, C.D. et al. (2008). *Introduction to Information Retrieval.* Cambridge University Press. [Book](https://nlp.stanford.edu/IR-book/)

## First Questions About a Document

`data/eval/overview_questions.jsonl` has 114 questions that people ask first, such as "Who is the defendant?" or "Who made this medicine?". Each document is alone in its store. 18 questions have no answer in the document. It measures `advanced_rag.document_overview` (`docs/architecture.md`, Overview of a document).

```mermaid
flowchart LR
    T[14 try questions on the law article] --> A[Adjust the wording] --> M[70 measure questions on 6 documents]
    M -->|false outcome found by reading| F[Outcome only as a checked quote] --> C[30 new confirm questions on 4 other documents]
```

Measure it (needs Ollama and the real documents; run inside `apps/backend-py/`; without `--overview` for the comparison; `--use measure` is the default):

```bash
python scripts/eval_overviews.py --use confirm --overview
```

### Result (2026-12-30, `qwen2.5:7b`, `basic`, three runs)

| Questions | Overview | Right | Said that there is no answer | Seconds to add a document | MLflow run |
|---|---|---|---|---|---|
| `confirm` | off | 16, 16, 17 of 26 | 4, 4, 4 of 4 | 17.1 | `abf8f32c8de0428a8f796030a5716809` |
| `confirm` | on | 24, 24, 24 of 26 | 4, 4, 4 of 4 | 25.7 | `30935b2baed4472484ace3b25a5bb7fd` |
| `measure` | off | 25, 25, 26 of 58 | 12, 12, 12 of 12 | 3.4 | `47dec5d3f4454a30a196d2c9bdfb5a71` |
| `measure` | on | 44, 44, 44 of 58 | 12, 12, 12 of 12 | 16.4 | `13c1530588fc47c59938b371a35db3f4` |
| `try` | off | 6, 6, 6 of 12 | 2, 2, 2 of 2 | 21.3 | `ba0c1ade91534ea1bf20ce0155793438` |
| `try` | on | 11, 11, 11 of 12 | 2, 2, 2 of 2 | 17.9 | `3838aa8aa9bb49d687b87ef3214a15a4` |

- Answers took about as long as without it. Adding a document takes about 9 to 13 seconds longer; the times also contain loading a model, so the two `try` rows cannot be compared.
- `measure` is no clean result, because the change to the outcome came from reading its first answers. `confirm` was written after the change was decided and before any of its answers was seen.
- No answer to a question about a verdict or sentence gave a false outcome, in any run. The overviews were also read by hand. One had said that a judge found no intent, about a person who was convicted; since then only a quote is kept. The other lines can be wrong: one overview says that a woman "lived with" her husband since 1963 and, one line later, that he lived apart from her since then. Only the second is true.
- Still not answered: 5 of the 58 `measure` questions and 1 of the 12 `try` questions find no passage, such as "How many people took part?" or "Who wrote this article?". The app then refuses, also with an overview.
- One answer got worse: the drug class of metformin.
- Switched on by default on 2026-12-31 after these runs.
- The author of the feature wrote the questions, and nobody else has checked them. Not measured: the setup `full`, several documents in one store, llama.cpp, other models.

## Facts in Summaries

`data/eval/summary_facts.jsonl` has the facts that a summary of each of 7 real documents should state, such as the accused, the court, the year and the outcome. They were written from the documents before the change. `scripts/eval_summaries.py` summarizes each document three times and looks for them. It measures `summaries.document_context` (`docs/architecture.md`, Document summaries).

```mermaid
flowchart LR
    T[Law article: adjust the wording] --> M[6 other documents, 3 summaries each]
    M --> P[Patterns count the facts]
    M --> R[Reading counts false statements]
```

Measure it (needs Ollama and the real documents; run inside `apps/backend-py/`; without `--context` for the comparison):

```bash
python scripts/eval_summaries.py --context
```

### Result (2027-01-01, `qwen2.5:7b`, 6 documents, 18 summaries each)

| Fact sheet | Facts found, three runs | Together | Seconds per summary | MLflow run |
|---|---|---|---|---|
| off | 31, 33, 33 of 40 | 97 of 120 | 217 | `01cab132780649daa2f9ae0139436d3f` |
| on | 37, 37, 32 of 40 | 106 of 120 | 313 | `71a3addc51974b9aaa085a133fe45106` |

The patterns found no false outcome in either setup. They cannot see most mistakes, so all 36 summaries were read and doubtful statements were looked up in the documents:

| Counted by reading, not in MLflow | off | on |
|---|---|---|
| Summaries with a false statement about a person, date, figure or decision | 13 of 18 | 7 of 18 |
| Such statements together | 25 | 9 |
| Summaries with a sentence cut off in the middle | 1 of 18 | 5 of 18 |

- Without the sheet, summaries told one murder trial as two cases, dated a judgment from 1972 to September 2026 (the print date on its pages; twice, once with a remark that this cannot be right), called the victim's father guilty of the killing, and gave a heart limit of 1.0% instead of under 40% three times.
- With the sheet, the main outcome and the year of the own case were right in all 18 summaries. Mistakes that are left: the victim Lim Hock Soon, a man, is "her" (twice), the victim is the employer of the accused, and the wrong accused is identified at the parade.
- The sheet costs something. A summary takes about 45% longer. No summary of *Constance Chee* says that she was also convicted of kidnapping, probably because the sheet has room for one outcome; one even says that this was left open. The share of diabetics with retinopathy (33.8%) is missing in all three summaries of the study; without the sheet it is missing in two.
- Cut sentences come from partial summaries that reach their length limit. The final text copies them.
- Years of cited cases: none was wrong in these 36 summaries. On the law article it still happens: a summary in the app after the switch dated *Alcock* to 1990 instead of 1991.
- The law article was used to adjust the wording, so it is no result: with the sheet, the year of its case was right in 3 of 3 summaries, at 143 to 154 seconds each (`2b431eb4b0d94db48a4abb12cfa0a115`). None names the judge, and all say that the case, not only the operation, "took place" in 1985.
- Switched on by default on 2027-01-01 after these runs.
- The reading was done by the AI assistant that built the feature, and it knew which setup it read. Nobody else has checked the count. Not measured: llama.cpp, other models, several documents at once.
