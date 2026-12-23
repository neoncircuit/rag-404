# Module 5: Desktop App & Deployment

## Overview

The Streamlit-based desktop application provides a chat interface for querying documents offline, with document upload, collection management, and generation settings.

## Running the App

The main app is now the Next.js web page started by `./run.sh` on `http://127.0.0.1:8404` (see `README.md` and `docs/setup_guide.md`). Streamlit remains for this module and for summaries, collections and model choice until `p5-web-library`.

### Via Launcher Script (Recommended)

Start the Streamlit app with the repo launcher, which validates the environment and keeps the 8501-8510 port search:
```bash
./run.sh --streamlit
```

Or use the Make shortcut for the same launch:
```bash
make streamlit
```

### Via Launcher Script Directly (run inside `apps/backend-py/`)

Launch the application using the Streamlit launcher script, which auto-selects an available port (8501-8510):
```bash
python examples/streamlit_launcher.py
```

### Direct

Start the application directly using Streamlit (run inside `apps/backend-py/`):
```bash
python -m streamlit run src/app/streamlit_app.py
```

If port 8501 is already occupied, specify an alternative port (run inside `apps/backend-py/`):
```bash
python -m streamlit run src/app/streamlit_app.py --server.port 8502
```

### Via Docker

Build and start both Compose services (web app on `127.0.0.1:8404`, Streamlit on `127.0.0.1:8501`):
```bash
docker compose --profile streamlit up
```

## Application Architecture

```mermaid
graph TD
    App["streamlit_app.py\nMain entry point, chat loop"]
    State["state.py\nSession state management"]
    Components["components.py\nReusable UI widgets"]
    Pipeline["RAGPipeline\nLazily initialized, cached"]

    App --> State
    App --> Components
    State --> Pipeline

    subgraph Widgets["UI Components"]
        Sidebar["Sidebar\nModel selector, resource monitor,\ncollections, settings"]
        DocUpload["Document Upload\nIngest + Summarize buttons"]
        ChatMsg["Chat Messages\nStreaming chat display"]
    end

    subgraph PipelineMethods["Pipeline Methods"]
        QueryStream["query_stream()\nRAG retrieval + generation"]
        SummarizeDoc["summarize_document()\nMap-reduce full-doc summary"]
    end

    Components --> Widgets
    Pipeline --> PipelineMethods
```

### Session State

Streamlit reruns the entire script on every user interaction. To avoid reloading the LLM (which takes 10-30 seconds), the pipeline is initialized once and stored in `st.session_state`.

```python
# state.py manages this automatically
pipeline = get_pipeline()  # Creates on first call, reuses after
```

## Features

- **Chat Interface**: Ask questions about uploaded documents
- **Streaming Responses**: Token-by-token output for responsive UX
- **Document Upload**: Support for PDF, TXT, DOCX, and Markdown files
- **Document Summarization**: Map-reduce full-document summary (covers all chunks, not just top-N)
- **Model Selector**: Switch between any installed Ollama model without restarting
- **Collection Management**: Organize documents into separate collections
- **Generation Settings**: Adjust temperature (default `0.2` for factual retrieval), max tokens, and retrieval count
- **Domain Presets**: Legal, medical, and general-purpose system prompts loaded from `config/prompt_templates.yaml`
- **Resource Monitor**: Live CPU%, RAM used/free, and VRAM usage

## Docker Deployment

The Dockerfile builds the web page in a Node stage and copies only its static output into the Python image:

```dockerfile
FROM node:24-slim AS frontend
# Installs pinned pnpm, installs from pnpm-lock.yaml, builds `out/`
FROM python:3.11-slim
# Installs build tools for llama-cpp-python and Python requirements
# Copies the backend and only `out/` from the frontend stage
# Starts `python -m api --container`; health check calls /api/health
```

The final image has no Node, `node_modules`, `.venv` or `.env`. Compose publishes the web app only on `127.0.0.1:${WEB_PORT:-8404}` and passes `WEB_PORT` into the container; the container listens on `0.0.0.0` only because of `--container`. It reaches Ollama on the host at `http://host.docker.internal:11434` through `extra_hosts`. Streamlit is a second service using the same image under the `streamlit` profile, published only on `127.0.0.1:8501`.

### Volume Mounts

```yaml
volumes:
  - ./models:/app/models                            # Pre-downloaded models
  - ./data:/app/data                                # Persistent vector store & cache
  - ./apps/backend-py/config:/app/apps/backend-py/config  # Configuration files
```

### Air-Gap Mode

For maximum security, disable all network access after setup:

```yaml
services:
  rag-404:
    network_mode: "none"  # No network access at all
```

With `network_mode: "none"` the container cannot reach host Ollama at `host.docker.internal`, so air-gap use needs a local model inside the container or network (for example a mounted GGUF with the `llama_cpp` backend).

## Configuration

Edit `config/model_config.yaml` to change the LLM backend, model, or default settings.

## Code Reference

- `src/app/streamlit_app.py` - Main application
- `src/app/components.py` - UI components
- `src/app/state.py` - Session state management
- `dockerfile` - Multi-stage container build (Node page build + Python API)
- `docker-compose.yaml` - Orchestration (`rag-404` web app, `streamlit` profile)
- `apps/frontend-ts/scripts/` - dev supervisor and frontend repair/build helpers used by `run.sh`

## References

- **Streamlit** - [Official Docs](https://docs.streamlit.io/) | [Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) | [GitHub](https://github.com/streamlit/streamlit)
- **Docker Compose** - [Compose File Reference](https://docs.docker.com/reference/compose-file/) | [Services (ports)](https://docs.docker.com/reference/compose-file/services/) | [Networking](https://docs.docker.com/compose/how-tos/networking/)
- **Docker Volumes** - [Bind Mounts](https://docs.docker.com/engine/storage/bind-mounts/) | [Volumes](https://docs.docker.com/engine/storage/volumes/)
