# Handoff — p5-api-library

## What changed

| File | Change |
| --- | --- |
| `src/rag/summarizer.py`, `summary_sections.py` | Whole-document summaries through layers 2 to 4 |
| `src/rag/pipeline.py` | `summarize_document()` returns an `AnswerStream`; 776 lines became 732 |
| `src/rag/answer_stream.py`, `retrieval_filter.py`, `vectorstore.py` | Progress; own chunk limit; chunks of one document in order. `get_all_chunks()` is removed |
| `src/llm/ollama_client.py` | Cloud models are neither listed nor loaded; `can_generate()` |
| `api/library.py`, `api/llm_models.py`, `api/services.py` | The endpoints; listing and switching models |
| `api/answers.py`, `api/jobs.py` | Streams split from the job lock; `progress` event |
| `api/errors.py` | Ollama stopping during an answer is `llm_unavailable`, not `internal` |
| `src/app/streamlit_app.py` | Progress and safety result of summaries |
| Tests | `test_summarizer.py`, `test_api_library.py`, `test_api_llm_models.py`, and changes in existing ones |
| Docs | `docs/web_api.md`, `docs/architecture.md`, `docs/lessons.md` |

No new dependency.

## Not run

- llama.cpp with a real model: no GGUF file is installed. Its switching is tested with a fake.
- A real cloud model: none is installed. The rule uses the name and the size on disk.
- The Streamlit app in a browser. Its progress line has a unit test.
- The quality of summaries was read, not measured.

## Deviations from task.md

- None.
