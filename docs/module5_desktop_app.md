# Module 5: Web App & Deployment

## Overview

RAG-404 runs as a local web app: a Next.js page in the browser and a small FastAPI server on `127.0.0.1`, both on your own machine. The page is built to static files, so one Python process serves everything and Node is needed only to build.

Earlier versions used Streamlit. The web page replaced it on 2026-12-24.

## Running the App

Start the finished app on `http://127.0.0.1:8404` (repairs the environment, starts Ollama, builds the page if it changed):
```bash
./run.sh
```

Develop with live reload, with the API on 8404 and the live page on `http://127.0.0.1:8405`:
```bash
make dev
```

Or start the app in Docker on `http://127.0.0.1:8404`:
```bash
docker compose up
```

## Application Architecture

```mermaid
graph TD
    Page["Next.js page\napps/frontend-ts/"]
    API["FastAPI routes\napi/"]
    Services["PipelineServices\nLoads the models once, in the background"]
    Lock["JobLock\nOne job at a time"]
    Pipeline["RAGPipeline\nsrc/rag/pipeline.py"]
    LLM["Ollama or llama.cpp"]
    Store[("ChromaDB")]

    Page -->|"question, document, setting"| API
    API -->|"token by token (server-sent events)"| Page
    API --> Lock
    API --> Services --> Pipeline
    Pipeline --> LLM
    Pipeline --> Store
```

The full contract, with every endpoint and event, is in [Web app and API contract](web_api.md).

### Why It Is Built This Way

- **Models load once.** Loading a model takes much longer than answering, so the server keeps one pipeline for all requests and starts loading it when the server starts.
- **One job at a time.** A normal graphics card fits one 7B model. A second request gets "busy" at once instead of waiting without a sign of life.
- **Answers are streamed.** The first words appear while the rest is still being written.
- **No RAG logic in the API.** It checks input and calls the pipeline, so the scripts and the page get the same answers and the same four security layers.
- **The server forgets conversations.** They live in the browser's memory and are gone when the page is closed.

## Features

- **Chat** with answers word by word, sources with page and score, and a warning when the final safety check finds something
- **Several chats** in a sidebar, each with its own collection. They can be renamed and deleted, and are never saved. A question can be edited and asked again, which removes its answer and everything after it
- **Figures** under each answer: tokens read and written, speed, time and how full the context is, with a warning if text did not fit
- **Copy** puts an answer with its sources on the clipboard
- **Read aloud** speaks an answer with an English voice of the computer. Browsers also offer voices that send the text to a server of their maker; these are never used. Without a local English voice there is no button
- **Refusal** ("404: answer not found") when the documents hold too little evidence
- **Documents**: preview, add, list and delete PDF, TXT, DOCX and Markdown files
- **Summaries** of a whole document, with progress. A chat question that asks for one gets an offer to start it, because an answer from a few passages can mix up cases
- **Collections** that keep documents apart, for example one per client
- **Model**: a menu beside the question lists the installed models and says which one was tested with this app. The page says which AI model is writing, and every answer names its model, also when copied. A refusal says that the model was not asked to write an answer
- **Settings**: temperature, answer length, number of text parts and least match, with free memory and graphics memory
- **Domain presets**: general, legal and medical, from `config/prompt_templates.yaml`
- **Results** of evaluation runs, basic and full side by side
- **Five colour schemes**, each light and dark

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

The final image has no Node, `node_modules`, `.venv` or `.env`. Compose publishes the web app only on `127.0.0.1:${WEB_PORT:-8404}` and passes `WEB_PORT` into the container; the container listens on `0.0.0.0` only because of `--container`. It reaches Ollama on the host at `http://host.docker.internal:11434` through `extra_hosts`.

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

- `api/main.py` - Creates the FastAPI app
- `api/__main__.py` - Starts it with `python -m api`
- `api/services.py` - Pipeline and models shared by all requests
- `apps/frontend-ts/app/page.tsx` - The page
- `apps/frontend-ts/lib/chat-stream.ts` - Reads the streamed answer
- `apps/frontend-ts/scripts/` - Dev supervisor and frontend repair/build helpers used by `run.sh`
- `dockerfile` - Multi-stage container build (Node page build + Python API)
- `docker-compose.yaml` - The `rag-404` service

## References

- **FastAPI** - [Official Docs](https://fastapi.tiangolo.com/) | [GitHub](https://github.com/fastapi/fastapi)
- **Next.js** - [Static Exports](https://nextjs.org/docs/app/guides/static-exports) | [GitHub](https://github.com/vercel/next.js)
- **Docker Compose** - [Compose File Reference](https://docs.docker.com/reference/compose-file/) | [Services (ports)](https://docs.docker.com/reference/compose-file/services/) | [Networking](https://docs.docker.com/compose/how-tos/networking/)
- **Docker Volumes** - [Bind Mounts](https://docs.docker.com/engine/storage/bind-mounts/) | [Volumes](https://docs.docker.com/engine/storage/volumes/)
