## Workflow Orchestration

### 1. Plan Node Default
- Enter plan mode for ANY non-trivial task (3+ steps or architectural decisions)
- If something goes sideways, STOP and re-plan immediately - DO NOT KEEP PUSHING
- Use plan mode for verification steps, not just building
- Write detailed specs upfront to reduce ambiguity

### 2. Subagent Strategy
- Use subagents liberally to keep main context window clean
- Offload research, exploration, and parallel analysis to subagents
- For complex problems, throw more compute at it via subagents
- One tack per subagent for focused execution

### 3. Self-Improvement Loop
- After ANY correction from the user: update `tasks/lessons.md` with the pattern
- Write rules for yourself that prevent the same mistake
- Ruthlessly iterate on these lessons until mistake rate drops
- Review lessons at session start for relevant project

### 4. Verification Before Done
- Never mark a task complete without proving it works
- Diff behaviour between main and your changes when relevant
- Ask yourself: "Would a staff engineer approve this?"
- Run tests, check logs, demonstrate correctness

### 5. Demand Elegance (Balanced)
- For non-trivial changes: pause and ask "is there a more elegant way?"
- If a fix feels hacky: "Knowing everything I know now, implement the elegant solution"
- Skip this for simple, obvious fixes - DO NOT OVER ENGINEER
- Challenge your own work before presenting it

### 6. Autonomous Bug Fixing
- When given a bug report: just fix it. Do not ask for hand-holding
- Point at logs, errors, failing tests - then resolve them
- Zero context switching required from the user
- Go fix failing CI tests without being told how

## Task Management

1. **Plan First**: Write plan to `tasks/todo.md` with checkable items
2. **Verify Plan**: Check in before starting implementation
3. **Track Progress**: Mark items complete as you go
4. **Explain Changes**: High-level summary at each step
5. **Document Results**: Add review section to `tasks/todo.md`
6. **Capture Lessons**: Update `tasks/todo.md` after corrections

## Important Instructions

- **Clear Code**: All functions are to be fitted with well documented docstrings(description, args and returns) and type hinting.
- **Copy Pastable**: All terminal commands inside documentation are to be inside a code snippet of its own, with its label stated before the snippet.
- **Flow Diagrams**: All documentation is required to have flow diagrams to provide a visual example of how the flow of the project works, preferably in the form of mermaid code snippets but drawio is fine as well.
- **Auto .venv**: All virtual environments are to be named `.venv` and set up in such a way that they are auto activated upon entering the project root via WSL.
- **Setup Ready**: Setup script should be up to date in such a way that when pulled from a fresh system, it is as if it has everything needed for deployment.
- **CICD DataOps**: CI/CD Pipelines are important to ensure that code quality is not compromised, so we need to run checks locally until they all clear before pushing.
- **MLOps MLFlow**: All performances of tested available models are to be accessed via MLFlow.

## Core Principles

- **Simplicity First**: Make every change as simple as possible. Impact minimal code.
- **No Laziness**: Find root causes. No temporary fixes. Senior developer standards.
- **Minimal Impact**: Changes should only touch what is necessary. Avoid introducing bugs.

---

## Project Context

**What it is**: A privacy-first, fully offline RAG system for professionals (lawyers, doctors) who cannot send sensitive documents to cloud AI providers due to HIPAA/privacy regulations.

**Project root**: `rag-404/` — never reference or navigate above this directory.

**Tech stack**:
| Layer | Technology |
|-------|-----------|
| LLM inference | Ollama (REST) + llama.cpp (direct GGUF) — dual backend |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2` default) |
| Vector store | ChromaDB (persistent, local) |
| UI | Streamlit |
| Caching | SQLite (zero extra dependencies) |
| Language | Python 3.10+ |
| Linter | ruff (`ruff.toml` at project root) |
| Tests | pytest |
| CI/CD | GitHub Actions (`.github/workflows/`) |
| Container | Docker + Docker Compose |

---

## Architecture Rules

- **No LangChain, no LlamaIndex** — everything is built from scratch for educational value and minimal dependencies
- **No cloud API calls** — no OpenAI, Anthropic, Cohere, or any external LLM/embedding service
- **No network calls at runtime** — after initial model download, the system must operate fully offline
- **Dual backend always** — any LLM feature must work with both `OllamaClient` and `LlamaCppClient` via `LocalLLMBase`
- **Factory pattern for backends** — use `create_client()` in `src/llm/utils.py`, never instantiate backends directly in app code
- **Config-driven** — behaviour is controlled via `config/model_config.yaml` and `config/prompt_templates.yaml`, not hardcoded

---

## Module Structure

```
src/
  llm/           # LLM backends: base.py, ollama_client.py, llama_cpp_client.py, embedding_client.py, utils.py
  rag/           # Pipeline: ingestion.py, chunker.py, retriever.py, vectorstore.py, pipeline.py
  prompt_engineering/  # templates.py, few_shot.py, chainer.py
  quantization/  # fundamentals.py, benchmark.py
  app/           # streamlit_app.py, components.py, state.py
  utils/         # logger.py, cache.py, resource_monitor.py, token_counter.py
  handlers/      # error_handler.py
config/          # model_config.yaml, prompt_templates.yaml, logging_config.yaml
data/            # cache/, embeddings/chroma/, outputs/, prompts/ — all gitignored except prompts/
models/          # GGUF files — gitignored
tests/           # test_*.py — mirrors src/ structure
```

**Adding new code**: place it in the appropriate existing module. Do not create new top-level directories without discussion.

---

## Code Conventions

### Docstrings
All functions and classes require docstrings. Format: description on a new line after `"""`, followed by `Args:` and `Returns:` sections where applicable.

```python
def my_function(param: str) -> bool:
    """
    Description of what this function does.

    Args:
        param: Description of the parameter.

    Returns:
        Description of the return value.
    """
```

### Type Hints
All function signatures require type hints on parameters and return values.

```python
def chunk_text(text: str, size: int = 512) -> list[str]:
```

### Imports
- Standard library first, then third-party, then local (`src.*`)
- Local imports use absolute paths from project root: `from src.llm.base import LocalLLMBase`
- No relative imports (`from . import ...`)

### Errors
Use custom exceptions from `src/handlers/error_handler.py`. Never raise bare `Exception`.

---

## Testing

- Tests live in `tests/`, mirroring the module they cover (e.g., `test_chunker.py` → `src/rag/chunker.py`)
- Run with: `pytest tests/ -v`
- Unit tests must not require a running Ollama instance or GPU — mock LLM/embedding clients
- Integration tests that need Ollama are tagged with `@pytest.mark.integration` and skipped in CI by default
- Shared fixtures are in `tests/conftest.py`

---

## Gitignored Assets (Not Reproducible via Git)

These must be set up manually or via `scripts/setup.py` on a fresh clone:
- `models/*.gguf` — download via `ollama pull <model>` or `scripts/download_models.py`
- `data/embeddings/chroma/` — rebuilt by re-ingesting documents
- `data/cache/*.db` — rebuilt automatically on first use
- `.env` — copied from `.env.example` by setup script
