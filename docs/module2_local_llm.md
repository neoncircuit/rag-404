# Module 2: Running LLMs Locally

## Overview

This module implements the core LLM inference layer, supporting two backends:

- **Ollama** - Manages models and provides a local REST API (recommended for most users)
- **llama.cpp** - Direct GGUF model loading for maximum control

Both backends run entirely on your machine. No data leaves localhost.

## Architecture

```mermaid
classDiagram
    class LocalLLMBase {
        <<abstract>>
        +load_model(model_name_or_path)
        +generate(prompt, max_tokens, temperature) str
        +generate_stream(prompt) Generator
        +count_tokens(text) int
        +unload_model()
        +context_size int
        +model_loaded bool
    }

    class OllamaClient {
        Ollama REST API
        localhost:11434
        +list_models() list
    }

    class LlamaCppClient {
        Direct GGUF loading
        llama-cpp-python
        +get_model_info() dict
    }

    LocalLLMBase <|-- OllamaClient
    LocalLLMBase <|-- LlamaCppClient
```

The `create_client()` factory function selects the backend based on config.

## Ollama Backend

Ollama is the recommended backend. It handles model downloads, quantization, and memory management automatically.

### Setup

Install Ollama:
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

Pull a model:
```bash
ollama pull mistral
```

Verify the installation:
```bash
ollama list
```

### Usage
```python
from src.llm.ollama_client import OllamaClient

client = OllamaClient()
client.load_model("mistral")

response = client.generate("What is HIPAA?", max_tokens=256)
print(response)
```

### Streaming
```python
for chunk in client.generate_stream("Explain data privacy"):
    print(chunk, end="", flush=True)
```

## llama.cpp Backend

For users who want direct control over model loading, GPU offloading, and context size.

### Setup

Install llama-cpp-python:
```bash
pip install llama-cpp-python
```

Download GGUF models to the models/ directory (run inside `apps/backend-py/`):
```bash
python scripts/download_models.py
```

### Usage
```python
from src.llm.llama_cpp_client import LlamaCppClient

client = LlamaCppClient(n_ctx=4096, n_gpu_layers=0)
client.load_model("models/mistral-7b-instruct-v0.2.Q4_K_M.gguf")

response = client.generate("What is HIPAA?", max_tokens=256)
```

## Configuration

Edit `config/model_config.yaml`:

```yaml
backend: "ollama"  # or "llama_cpp"

ollama:
  host: "http://localhost:11434"
  default_model: "mistral"

llama_cpp:
  default_model: "models/mistral-7b-instruct-v0.2.Q4_K_M.gguf"
  n_ctx: 4096
  n_gpu_layers: 0
```

## Generation Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `max_tokens` | 512 | Maximum tokens to generate |
| `temperature` | 0.7 | Randomness (0 = deterministic, 1 = creative) |
| `top_p` | 0.9 | Nucleus sampling threshold |
| `stop` | None | Stop sequences to halt generation |

## Embedding Model

The `LocalEmbeddingClient` uses Sentence Transformers for document/query embedding:

```python
from src.llm.embedding_client import LocalEmbeddingClient

embedder = LocalEmbeddingClient(model_name="all-MiniLM-L6-v2")
embedder.load_model()

vectors = embedder.embed_documents(["Document 1 text", "Document 2 text"])
query_vec = embedder.embed_query("search query")
```

## Performance Tuning

- **n_threads**: Set to your CPU core count for optimal throughput
- **n_gpu_layers**: Offload layers to GPU (NVIDIA only). Use -1 for all layers
- **n_ctx**: Larger context = more RAM. Start with 2048, increase if you have RAM
- **temperature**: Lower = faster (fewer sampling steps)

## Code Reference

- `src/llm/base.py` - Abstract interface
- `src/llm/ollama_client.py` - Ollama backend
- `src/llm/llama_cpp_client.py` - llama.cpp backend
- `src/llm/embedding_client.py` - Sentence Transformers wrapper
- `src/llm/utils.py` - Factory functions and model utilities
- `src/utils/resource_monitor.py` - RAM/GPU monitoring
- `src/utils/token_counter.py` - Token counting

## References

- **Ollama** - [Official Docs](https://docs.ollama.com) | [GitHub](https://github.com/ollama/ollama) | [API Reference](https://github.com/ollama/ollama/blob/main/docs/api.md)
- **llama.cpp** - [Official Repository](https://github.com/ggml-org/llama.cpp) | [Build Docs](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md)
- **Sentence Transformers** - [Official Docs (SBERT.net)](https://sbert.net/) | [Pretrained Models](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html) | [GitHub](https://github.com/huggingface/sentence-transformers)
- **Hugging Face Hub** - [Model Hub](https://huggingface.co/models) | [Downloading Models](https://huggingface.co/docs/hub/en/models-downloading)
- **GGUF Format** - [Specification](https://github.com/ggml-org/ggml/blob/master/docs/gguf.md) | [Using GGUF with llama.cpp](https://huggingface.co/docs/hub/en/gguf-llamacpp)
