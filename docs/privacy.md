# Privacy

## Data Locality Guarantee

RAG-404 is designed so that **all application data stays on your machine**:

```mermaid
flowchart LR
    subgraph Local["Your Machine - All Data Stays Here"]
        direction TB
        Docs[Documents\nPDF, DOCX, TXT] --> Pipeline[RAG Pipeline]
        Pipeline --> LLM[Local LLM\nOllama / llama.cpp]
        Pipeline --> Embed[Local Embeddings\nSentence Transformers]
        Pipeline --> DB[(ChromaDB\ndata/embeddings/)]
        Pipeline --> Cache[(SQLite Cache\ndata/cache/)]
        Pipeline --> Logs[Logs\ndata/outputs/]
    end

    Cloud[Cloud / Internet] -.-x|No connection\nafter setup| Local

    style Cloud fill:#fee,stroke:#c00
    style Local fill:#efe,stroke:#0a0
```

| Component | Where Data Lives | Network Access |
|-----------|-----------------|----------------|
| LLM inference | Local (Ollama/llama.cpp) | None |
| Embeddings | Local (Sentence Transformers) | None after download |
| Vector store | Local (ChromaDB in data/embeddings/) | None (anonymous telemetry disabled) |
| Cache | Local (SQLite in data/cache/) | None |
| Documents | Local (never copied to cloud) | None |
| Logs | Local (data/outputs/) | None |
| Copy | The clipboard of the operating system. Other programs can read it | None by the app. Windows sends the clipboard to other devices only if that is turned on in its settings |
| Read aloud | The browser speaks with a voice of the operating system | None. Voices that the browser marks as online are never used |

This project does **not** claim regulatory certification (for example HIPAA, GDPR, or equivalent). Local processing reduces exposure versus cloud chat tools, but organizational policy, access control, and encryption remain your responsibility.

## Network Access Points

The system accesses the network only for initial setup:

1. **Model download** (one-time): Ollama pulls from ollama.ai, or GGUF from Hugging Face
2. **Embedding model download** (one-time): Sentence Transformers from Hugging Face
3. **pip install** (one-time): Python package installation
4. **pnpm install** (one-time or repair): frontend packages from the committed `pnpm-lock.yaml`

After setup, the RAG runtime is intended to operate with **zero network connectivity**. Frontend `next dev` and `next build` have update checks, agent rules and telemetry off, and `scripts/next.mjs` sets `npm_config_registry=http://127.0.0.1:9/` so Node's own tooling does not contact `registry.npmjs.org`; a healthy `./run.sh` start does not reinstall or rebuild.

Optional evaluation judges (`gemini`, `anthropic`) are opt-in and cloud-backed. They receive the question, the answer, the retrieved passages and the checked notes. Keep the judge backend on `ollama` for fully local scoring. Results files in `data/outputs/eval/` also contain the retrieved passages; they are gitignored and stay on your machine.

## Air-Gap Deployment

For environments requiring complete network isolation:

### Docker

The `rag-404` service listens on `0.0.0.0` inside the container only because it starts with `--container`; Compose publishes it on loopback only (`127.0.0.1:${WEB_PORT:-8404}:${WEB_PORT:-8404}`). The container reaches host Ollama at `http://host.docker.internal:11434` via `extra_hosts: ["host.docker.internal:host-gateway"]`, which overrides `OLLAMA_HOST=http://localhost:11434` from the root `.env`. The image contains neither `.env`, `.venv` nor `node_modules`.

### Option 1: Docker with network_mode: none

Add the following to docker-compose.yaml to disable all network access after setup:

```yaml
services:
  rag-404:
    network_mode: "none"
```

This also cuts the container off from host Ollama, so use a local model inside the container or network (for example a mounted GGUF with `llama_cpp`) for air-gap runs.

### Option 2: Pre-download everything

1. Download models on an internet-connected machine
2. Transfer models via USB/secure file transfer
3. Place in the `models/` directory
4. Run with no network

### Option 3: Firewall rules

Block all outbound traffic for the application process.

## Telemetry

- ChromaDB anonymous telemetry is **disabled** in `ChromaVectorStore` via `Settings(anonymized_telemetry=False)`.
- Next.js telemetry, update checks and agent rules are **off** in `next.config.ts` and `scripts/next.mjs`; the build and dev server point the npm registry at an unreachable loopback address.
- Hugging Face usage reporting is **off** (`HF_HUB_DISABLE_TELEMETRY`, set in `config/__init__.py`). Embedding and reranker models load from disk first and are downloaded only when missing.
- The application itself does not implement usage analytics or phone-home checks.
- Third-party packages may still behave differently if you bypass the project wrappers; prefer the provided `ChromaVectorStore` and air-gap options above.

## What RAG-404 Does NOT Do

- Does not send documents or chat content to cloud LLM APIs during normal RAG use
- Does not require an internet connection after initial model download (when using local backends)
- Does not store data outside the local `data/` and `models/` directories
- Does not certify compliance with any specific privacy regulation

- **Document types protect nothing.** Limiting a question to types is for better answers, not for access. "Patient record" or "Staff record" is only a label for sorting. Anyone who can open the page can read every document in it, and a suggested type can be wrong

## Security Best Practices

1. **Full-disk encryption** on the machine running RAG-404
2. **Strong OS-level access controls** (login credentials, screen lock)
3. **Regular backups** of the `data/` directory
4. **Log monitoring** of `data/outputs/rag_system.log`
5. **Model provenance**: Only download models from trusted sources (Ollama official, Hugging Face)
6. Keep optional cloud evaluation judges disabled for confidential corpora

## References

- **ChromaDB telemetry settings** - [Configuration](https://docs.trychroma.com/docs/overview/telemetry)
- **Docker network isolation** - [Compose Networking](https://docs.docker.com/compose/how-tos/networking/) | [network_mode reference](https://docs.docker.com/reference/compose-file/services/)
