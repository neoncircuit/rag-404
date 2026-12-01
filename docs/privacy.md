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

This project does **not** claim regulatory certification (for example HIPAA, GDPR, or equivalent). Local processing reduces exposure versus cloud chat tools, but organizational policy, access control, and encryption remain your responsibility.

## Network Access Points

The system accesses the network only for initial setup:

1. **Model download** (one-time): Ollama pulls from ollama.ai, or GGUF from Hugging Face
2. **Embedding model download** (one-time): Sentence Transformers from Hugging Face
3. **pip install** (one-time): Python package installation

After setup, the RAG runtime is intended to operate with **zero network connectivity**.

Optional evaluation judges (`gemini`, `anthropic`) are opt-in and cloud-backed. Keep the judge backend on `ollama` for fully local scoring.

## Air-Gap Deployment

For environments requiring complete network isolation:

### Option 1: Docker with network_mode: none

Add the following to docker-compose.yaml to disable all network access after setup:

```yaml
services:
  rag-404:
    network_mode: "none"
```

### Option 2: Pre-download everything

1. Download models on an internet-connected machine
2. Transfer models via USB/secure file transfer
3. Place in the `models/` directory
4. Run with no network

### Option 3: Firewall rules

Block all outbound traffic for the application process.

## Telemetry

- ChromaDB anonymous telemetry is **disabled** in `ChromaVectorStore` via `Settings(anonymized_telemetry=False)`.
- The application itself does not implement usage analytics or phone-home checks.
- Third-party packages may still behave differently if you bypass the project wrappers; prefer the provided `ChromaVectorStore` and air-gap options above.

## What RAG-404 Does NOT Do

- Does not send documents or chat content to cloud LLM APIs during normal RAG use
- Does not require an internet connection after initial model download (when using local backends)
- Does not store data outside the local `data/` and `models/` directories
- Does not certify compliance with any specific privacy regulation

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
