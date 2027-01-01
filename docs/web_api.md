# Web app and API contract

What the Next.js page (`apps/frontend-ts/`) and the local API (`apps/backend-py/api/`, imported as `api`) promise each other. Both sides are built from this file. Change this file first if the design changes.

```mermaid
sequenceDiagram
    participant B as Browser page
    participant A as API (127.0.0.1)
    participant P as RAGPipeline
    B->>A: POST /api/chat
    A->>A: Check Host, Origin and body
    A->>P: query_stream() in one worker thread
    P-->>A: sources (layers 1-3 applied)
    A-->>B: event: sources
    loop each token
        P-->>A: token
        A-->>B: event: token
    end
    P-->>A: layer 4 result
    A-->>B: event: done
```

## Ground rules

1. **No RAG logic in the API.** It checks input, calls `src/` and turns results into JSON. The four security layers stay in the pipeline.
2. **One origin.** In normal use the API serves the built page and `/api/*` on `http://127.0.0.1:8404`. No CORS headers. With `python -m api --dev`, the API also accepts the live Next.js page on `WEB_PORT + 1` (default 8405) from both `127.0.0.1` and `localhost`; Next forwards `/api/*` to the API only in development, because a static export does not support rewrites. `--dev` and `--container` exclude each other.
3. **No outside requests.** FastAPI's `/docs` and `/redoc` pages load scripts from a CDN, so they are switched off (`docs_url=None, redoc_url=None`). FastAPI's own telemetry is switched off too. The page bundles its fonts and icons. Next.js telemetry, update checks and agent rules are off, and `scripts/next.mjs` points `npm_config_registry` at an unreachable loopback port so neither `next dev` nor `next build` contacts `registry.npmjs.org`.
4. **Loopback only, except in a container.** `web.host` must be `127.0.0.1` or `localhost`; a config with `host: 0.0.0.0` is refused. Only the `--container` flag listens on `0.0.0.0`, and Compose publishes the container port on `127.0.0.1` only.
5. **Conversations stay in browser memory; only the look is stored.** The page sends history with each question. It keeps several chats, and all are gone after a reload. A changed question takes the place of the old one: its answer and everything after it are removed, and only the messages before it are sent. Each chat belongs to the collection it was started in and sends only its own messages, so text from one collection does not reach questions about another. Opening a chat of another collection opens that collection first; while it is not open, the chat can only be read. The server never stores it. The page stores only the chosen colour scheme and mode in `localStorage` under `rag-404-look`; no question, answer or cookie is stored.
6. **The API never downloads a model.** `OllamaClient.load_model()` pulls a missing model, so the API checks the installed list first and answers 503 `llm_unavailable` instead.
7. **Cloud judges are not offered in the web app.** Evaluation stays in `scripts/run_eval.py`; the page only shows its results.

## Request checks

| Check | Rule | Failure |
|---|---|---|
| `Host` | Must be in `web.allowed_hosts` (default `127.0.0.1` and `localhost` on the app's port). Stops DNS rebinding | 403 `forbidden_origin` |
| `Origin` | If present, must be the app's own origin (`http://127.0.0.1:8404` or `http://localhost:8404`). With `--dev`, also the live page's origins on `WEB_PORT + 1` (default 8405) for both names; any other origin is refused. If absent and `Sec-Fetch-Site` is `cross-site` or `same-site`, reject | 403 `forbidden_origin` |
| JSON body | Unknown fields rejected; numbers outside the ranges below rejected | 422 `invalid_request` |
| Upload | The file itself is the body (`application/octet-stream`), its name is in the `X-Filename` header, percent-encoded as UTF-8. The name is not in the address, because addresses are written to the server log. `.pdf`, `.txt`, `.md` or `.docx`; at most `web.max_upload_mb` (50), counted while reading | 415 or 413; 422 `invalid_request` for a missing or unusable name |

Every response carries a Content-Security-Policy with `default-src 'self'` and `connect-src 'self'`. The Next.js export contains inline scripts: allow them by hash, not with `'unsafe-inline'`. Hashes are read when the API starts, so rebuilding the page requires restarting the API.

## Answering a question

`POST /api/chat`

```json
{
  "question": "What did the court decide?",
  "history": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
  "settings": {
    "domain": "legal", "temperature": 0.2, "max_tokens": 512,
    "n_results": 5, "min_confidence": 0.3, "refuse_injection": true,
    "document_types": ["judgment"]
  }
}
```

| Field | Allowed | Default |
|---|---|---|
| `question` | 1–1000 characters, not only spaces. The sanitizer silently cuts longer text, so the API rejects it instead | required |
| `history` | Earlier messages only, without the current question; at most 20, each up to 20,000 characters. The server uses the newest that fit; if it left some out, a warning of the `done` event says so | `[]` |
| `domain` | `default`, `legal`, `medical`. Never free prompt text | `default` |
| `temperature` | 0–1.5 | 0.2 |
| `max_tokens` | 64–2048 | 512 |
| `n_results` | 1–20; safety layer 2 passes on at most `security.retrieval.max_chunks` (5), so `GET /api/settings` names that as the highest value | 5 |
| `min_confidence` | 0–1 | 0.3 |
| `refuse_injection` | `true` or `false`: whether the question guard checks this question. Other types are rejected. It is not remembered, and does nothing if `security.enabled` is false | `security.query.refuse_injection` |
| `document_types` | 1–50 names from `document_types.options` of `GET /api/settings`: only these documents are searched. An empty list and unknown names are rejected | all documents |

The reply is `text/event-stream`. `EventSource` cannot send a POST, so the page reads it with `fetch`. Events, in order:

| Event | Data | Count |
|---|---|---|
| `sources` | `{"sources": [Source], "model": "qwen2.5:7b" \| null}`; an empty list and null for a refusal. For a question it is sent after the search, before the model starts to write | 1, unless `error` comes first |
| `progress` | `{"stage": "read" \| "combine", "step": 3, "steps": 12}`; summaries only, before the text starts | 0 or more |
| `token` | `{"text": "..."}` | 0 or more |
| `done` | `{"refusal": null \| "low_confidence" \| "blocked_question", "validation": {"passed": true, "warnings": []}, "latency_ms": 3600, "usage": null \| TokenUsage, "model": "qwen2.5:7b" \| null}` | 1, unless `error` |
| `error` | `{"code": "...", "message": "..."}`; ends the stream | 0 or 1 |

- `Source` = `{"index": 1, "filename": "case.pdf", "page": 3, "score": 0.57, "snippet": "first 500 characters", "ocr_backend": null, "region": null}`. `index` matches the `[1]` in the answer. `region` is `"footnote"` for a footnote of a PDF (only with `ingestion.pdf.footnote_detection`), `"overview"` for a text that the model wrote about the document (only with `advanced_rag.document_overview`; it has no page, its score is 0 and its snippet is complete), else null. File paths on disk are never sent.
- `TokenUsage` = `{"calls": 2, "read_tokens": 1450, "written_tokens": 120, "tokens_per_second": 45.3, "context_used": 1390, "context_size": 4096, "context_cut": false}`. It adds up all model calls of the answer; `context_used` is that of the fullest call. `tokens_per_second` and `context_size` are null if unknown. `usage` is null if no model was asked. `context_cut` means that text was lost because it did not fit (`docs/architecture.md`, Token counts).
- `model` is the model that was in use when the answer started, so an answer keeps its name after a switch. It is null if the pipeline refused, because no model wrote that text. `sources` has it as well, so the page can name the model while it writes.
- `refusal` covers only the pipeline's own checks: too little evidence (`low_confidence`; with `document_types`, the text says that the search was limited), or a question refused by the question guard (`blocked_question`, only when `refuse_injection` is on for this question). When the model itself says the context has no answer, that is normal answer text.
- `validation.warnings` with `passed: true` are notes for the user, for example that parts of a document or instructions to an AI were left out.
- **Layer 4 runs after the text has been shown**. If `validation.passed` is false, the page must show the warning on that answer.
- If the check did not run, `passed` is false and a warning says so. It is never reported as passed.
- The server is free again before `done` or `error` is sent, so the page can ask the next question at once.
- A stream that ends without `done` or `error` counts as failed.

**The page shows answers as text with basic formatting only.** No images, raw HTML or clickable links from the model: an image address in an answer could send document text to an outside server.

## Comparing two setups

`POST /api/compare` with `{"question", "setup": "basic" | "full", "domain", "refuse_injection"}` answers one question with the exact settings of an evaluated setup (`CONFIGURATIONS` in `src/eval/run_config.py`). The reply is the same stream as for a chat question. `refuse_injection` works as in the chat and only decides whether the question is answered at all. Nothing else can be set and there is no history, so it answers as it was measured. The page asks `basic`, then `full`.

```mermaid
flowchart LR
    Q[Question] --> B[basic: open collection, chunks by sentences]
    B --> F["full: collection &lt;name&gt;-full, recursive chunks"]
    F --> S[Both answers side by side]
```

- `full` was measured with other chunks than the app stores, so the documents are stored a second time in `<name>-full`. `POST /api/compare/documents` adds a file to that copy, with the same request and reply as `POST /api/documents`. Only `./run.sh --demo` calls it; the page does not.
- The copy must hold exactly the documents of the open collection, all cut by the recursive rule. Otherwise both setups answer 409 `compare_unavailable`, `compare` in the status is false, and the page hides the view. This is the normal state.
- If the re-ranker cannot be loaded, `full` answers with an error, never without it.
- `latency_ms` is the time of one answer. Scores of `full` come from the re-ranker and can be negative, so they cannot be compared with those of `basic`.

## Long-running work

- **One job at a time**, because the GPU fits one 7B model. Chat, summary, upload, preview, delete and every change of collections or the model share one lock. A second request gets 409 `busy` straight away; it does not queue. Reads such as status and documents still work.
- **Run each stream from start to finish in one worker thread** and pass events through a queue. Letting the web framework resume the generator on different threads loses the MLflow run, because MLflow tracks it per thread.
- **If the browser disconnects**, stop generating, close the generator in its own thread, and release the lock.
- **The page names the collection it shows** in an `X-Collection` header with every question, summary, upload and deletion. If another one is open, for example after a restart or a change in a second tab, the server does nothing and answers 409 `collection_changed`. Without the header there is no check; the page leaves it out only until the first status reply.
- **The models load when the server starts.** If Ollama does not answer yet, the server asks again every 5 seconds.
- **Adding a document cannot be stopped halfway.** If the browser disconnects, the work goes on and keeps the lock until it ends.

## Other endpoints

| Method and path | Does | Returns |
|---|---|---|
| `GET /api/health` | Server is up; no model call | `{"status": "ok"}` |
| `GET /api/status` | State of the server; never fails because one part is down | `{"ready", "busy", "backend", "model", "llm_reachable", "collection", "chunks", "compare", "ram": {"available_gb", "total_gb"}, "gpu": {"free_mb", "total_mb"} \| null}`; unknown values are `null`. `compare` is true when the open collection has a matching copy for the `full` setup, see [Comparing two setups](#comparing-two-setups) |
| `GET /api/settings` | Defaults and ranges, so the page does not repeat them. `refuse_injection` is where the "Block suspicious questions" switch starts; null means security is off, and the page shows no switch | `{"domain": {"default", "options"}, "temperature": {"default", "min", "max"}, …, "refuse_injection": true \| false \| null, "document_types": {"options": ["study", …, "unknown"], "suggest": false}, "limits": {"question_chars", "history_items", "history_item_chars", "upload_mb", "upload_types"}}` |
| `GET /api/models` | Installed models that can answer, and the current one. Embedding models and Ollama cloud models are left out. `tested` is true for the names in `web.tested_models`; the page warns about the others | `{"current": "...", "models": [{"name": "...", "size_gb": 4.7, "tested": true}]}` |
| `PUT /api/models/current` | Load another listed model: `{"name": "..."}`. Lasts until the API restarts | `{"current": "..."}` |
| `GET /api/documents` | Documents in the current collection | `[{"document_id", "filename", "file_type", "chunk_count", "document_type", "document_type_by"}]`; `document_type` is `unknown` if nobody chose one; `document_type_by` is `model`, `user` or null |
| `PUT /api/documents/{document_id}/type` | Store the type the user chose: `{"type": "judgment"}`, one of `document_types.options` from the settings. It stays when the same file is added again | `{"document_type", "document_type_by": "user"}` |
| `POST /api/documents/preview` | Extract text without storing it | `{"filename", "text", "characters", "pages", "quality": {"status": "ok" \| "warning" \| "critical", "message"} \| null}`; `text` is the first 2000 characters; `pages` and `quality` are `null` except for PDFs |
| `POST /api/documents` | Ingest one file. The same content again replaces the earlier copy | `{"filename", "chunks_created", "seconds"}` |
| `DELETE /api/documents/{document_id}` | Delete it from the vector store **and the keyword index** | 204 |
| `POST /api/documents/{document_id}/summary` | Summarise the whole document; no body. Long documents take minutes | same stream as chat: empty `sources`, then `progress`, `token` and `done`. `warnings` says how many parts a safety filter left out, also when `passed` is true |
| `GET /api/collections` | List | `{"current": "...", "collections": ["..."]}` |
| `POST /api/collections` | Create, without switching: `{"name": "..."}`, 3–63 letters, digits, `.`, `_` or `-`, with a letter or digit at both ends. An existing name is refused with 409 `exists` | 201, same as the list |
| `PUT /api/collections/current` | Switch: `{"name": "..."}`. Never creates one. Lasts until the API restarts, which opens `default` | same as the list |
| `DELETE /api/collections/{name}` | Delete it with all its documents; the current one is refused with 409 `in_use` | 204 |
| `GET /api/evals` | Runs in `data/outputs/eval/*.json`, newest first. A damaged file is named and does not hide the others | `{"runs": [Run], "unreadable": ["name"]}`; `Run` = `{"name", "domain", "started_at", "git_commit", "generation_model", "judge": {"backend", "model"}, "limit", "allow_unverified", "configs": ["basic", …]}` |
| `GET /api/evals/{name}` | One listed run; other names get 404. Answers and raw error texts in the file are not sent, because errors can hold paths or keys | `Run`, with `configs` as `[{"name" \| null, "settings", "chunks", "mlflow_run_id" \| null, "judge_failures", "failed_questions", "overall": Group, "categories": {"analytical": Group, …}}]`; `Group` = `{"questions": 6, "measures": {"recall_at_k": {"mean": 0.68, "n": 6 \| null}}}`; a measure without a value is left out |

## Errors

`{"error": {"code": "busy", "message": "Another answer is being generated."}}`

| Status | Code | When |
|---|---|---|
| 403 | `forbidden_origin` | Host or Origin check failed |
| 404 | `not_found` | Unknown path, document, collection, model or results file |
| 409 | `busy`, `in_use`, `exists`, `collection_changed`, `compare_unavailable` | Job running; deleting the current collection; creating one that exists; `X-Collection` names another collection than the open one; no matching copy for `full` |
| 413, 415 | `file_too_large`, `unsupported_file` | Upload checks |
| 422, 405 | `invalid_request` | Body failed validation; wrong method for the path |
| 422 | `blocked_content` | `SecurityValidationError` or `ContentSanitizationError` from a security layer |
| 422 | `extraction_failed` | `DocumentIngestionError`, or no text found |
| 503 | `llm_unavailable` | `OllamaConnectionError`, `ModelLoadError`, `InsufficientMemoryError` |
| 503 | `page_not_built` | `out/index.html` is missing; run `pnpm build` in `apps/frontend-ts/` |
| 500 | `internal` | Anything else. Details go to the log, never to the page |

Messages never include file paths, prompts or document text. After a stream has started, the status is already 200, so the same codes arrive as an `error` event.

## Settings and commands

The task that builds each part adds it to `AGENTS.md`, `.env.example` and `config/` in the same change (rule 16).

- `config/model_config.yaml` → `web:` with `host: 127.0.0.1`, `port: 8404`, `allowed_hosts`, `max_upload_mb: 50`, `tested_models`. The old `dev_origin` setting is removed; the live page's origins are added only by `--dev` (`p5-api-chat`, `p5-dev-commands`).
- `.env` → `WEB_PORT=8404` (`p5-api-chat`).
- `python -m api` serves the built page on 8404. `python -m api --dev` reloads on Python/YAML changes in `api/`, `src/` and `config/` and accepts the live page's origins; open answers are given 2 seconds to finish before reload. `python -m api --container` listens on `0.0.0.0` for Docker and is the only way to do so (`p5-dev-commands`).
- `./run.sh` builds the page if its inputs changed, then serves it on 8404. `./run.sh --demo` also runs `scripts/prepare_demo.py`, which uses only the endpoints above (`p3-prepare-demo`). `make dev`, `pnpm dev` (`apps/frontend-ts/`) and `./run.sh --dev` run the API on 8404 plus the Next.js live page on 8405, with `/api` forwarded to the API; `next.config.ts` disables compression, raises the proxy timeout to 600,000 ms so answers stream token by token, and raises the proxied request body limit to 60 MB so 50 MB uploads reach the API (`p5-api-documents`). (`p5-dev-commands`).
- Docker builds the page in a `node:24-slim` stage, copies only `out/` into the Python image, runs `python -m api --container`, and checks `/api/health`. Compose publishes `127.0.0.1:${WEB_PORT:-8404}:${WEB_PORT:-8404}`, sets `OLLAMA_HOST=http://host.docker.internal:11434` with `extra_hosts` (`p5-dev-commands`).

## Test rules

- API tests use fakes for the pipeline, models and vector store: no network, no Ollama.
- Frontend unit tests use a fake `fetch`.
- One browser test starts the real page and API with a fake pipeline, asks a question, and fails on any request that leaves `127.0.0.1`.
