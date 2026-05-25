# Privacy & Compliance

## Data Locality Guarantee

RAG-404 is designed so that **all data stays on your machine**:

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
| Vector store | Local (ChromaDB in data/embeddings/) | None |
| Cache | Local (SQLite in data/cache/) | None |
| Documents | Local (never copied to cloud) | None |
| Logs | Local (data/outputs/) | None |

## Network Access Points

The system accesses the network only for initial setup:

1. **Model download** (one-time): Ollama pulls from ollama.ai, or GGUF from Hugging Face
2. **Embedding model download** (one-time): Sentence Transformers from Hugging Face
3. **pip install** (one-time): Python package installation

After setup, the system operates with **zero network connectivity**.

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

## HIPAA Considerations

While RAG-404 keeps data local, HIPAA compliance involves additional requirements:

- **Access controls**: The application does not implement user authentication. Deploy behind your organization's access controls.
- **Audit logging**: The system logs queries and operations to `data/outputs/rag_system.log`. These logs should be retained per your organization's policy.
- **Encryption at rest**: The local files (ChromaDB, cache) are not encrypted by default. Use full-disk encryption (BitLocker, FileVault, LUKS) for the machine running RAG-404.
- **Data retention**: Manage document lifecycle according to your policies. Use collection management to organize and delete data as needed.
- **BAA**: Since no third-party cloud service processes PHI, no Business Associate Agreement is needed for the RAG system itself.

## What RAG-404 Does NOT Do

- Does not send data to any external API
- Does not include telemetry or analytics
- Does not phone home or check for updates
- Does not store data anywhere except the local `data/` directory
- Does not require an internet connection after initial setup

## Security Best Practices

1. **Full-disk encryption** on the machine running RAG-404
2. **Strong OS-level access controls** (login credentials, screen lock)
3. **Regular backups** of the `data/` directory
4. **Log monitoring** of `data/outputs/rag_system.log`
5. **Model provenance**: Only download models from trusted sources (Ollama official, Hugging Face)

## References

- **HIPAA Security Rule** - [HHS.gov Overview](https://www.hhs.gov/hipaa/for-professionals/security/index.html) | [Summary](https://www.hhs.gov/hipaa/for-professionals/security/laws-regulations/index.html) | [Guidance](https://www.hhs.gov/hipaa/for-professionals/security/guidance/index.html)
- **HIPAA Privacy Rule** - [HHS.gov Overview](https://www.hhs.gov/hipaa/for-professionals/privacy/index.html)
- **HIPAA FAQ** - [Security Rule FAQ](https://www.hhs.gov/hipaa/for-professionals/faq/security-rule/index.html)
- **Docker network isolation** - [Compose Networking](https://docs.docker.com/compose/how-tos/networking/) | [network_mode reference](https://docs.docker.com/reference/compose-file/services/)
