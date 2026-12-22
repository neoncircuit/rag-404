# Module 5: Desktop App & Deployment

## Overview

The Streamlit-based desktop application provides a chat interface for querying documents offline, with document upload, collection management, and generation settings.

## Running the App

### Via Launcher Script (Recommended)

Launch the application using the provided launcher script, which validates the environment and auto-selects an available port (8501-8510) (run inside `apps/backend-py/`):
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

Build and start the application container using Docker Compose (auto-selects port in 8501-8510 range):
```bash
docker compose up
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

The Dockerfile builds a self-contained image:

```dockerfile
FROM python:3.11-slim
# Installs build tools for llama-cpp-python
# Copies app code
# Exposes port 8501
```

### Volume Mounts

```yaml
volumes:
  - ./models:/app/models     # Pre-downloaded models
  - ./data:/app/data         # Persistent vector store & cache
  - ./config:/app/config     # Configuration files
```

### Air-Gap Mode

For maximum security, disable all network access after setup:

```yaml
services:
  rag-404:
    network_mode: "none"  # No network access at all
```

## Configuration

Edit `config/model_config.yaml` to change the LLM backend, model, or default settings.

## Code Reference

- `src/app/streamlit_app.py` - Main application
- `src/app/components.py` - UI components
- `src/app/state.py` - Session state management
- `dockerfile` - Container build
- `docker-compose.yaml` - Orchestration

## References

- **Streamlit** - [Official Docs](https://docs.streamlit.io/) | [Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) | [GitHub](https://github.com/streamlit/streamlit)
- **Docker Compose** - [Compose File Reference](https://docs.docker.com/reference/compose-file/) | [Services (ports)](https://docs.docker.com/reference/compose-file/services/) | [Networking](https://docs.docker.com/compose/how-tos/networking/)
- **Docker Volumes** - [Bind Mounts](https://docs.docker.com/engine/storage/bind-mounts/) | [Volumes](https://docs.docker.com/engine/storage/volumes/)
