# Model Selection Guide

## Quick Recommendation

| Your RAM | LLM Model | Embedding Model | Backend |
|----------|----------|----------------|---------|
| 4-8 GB | phi (Ollama) or phi-2 Q4_K_M | all-MiniLM-L6-v2 | Ollama |
| 8-16 GB | mistral (Ollama) or Mistral-7B Q4_K_M | all-MiniLM-L6-v2 | Either |
| 16-32 GB | llama3 (Ollama) or Llama-3-8B Q5_K_M | BAAI/bge-base-en-v1.5 | Either |

## LLM Models

### Via Ollama (Recommended)

Pull Phi for 4-8 GB RAM systems:
```bash
ollama pull phi        # ~1.7GB, good for 4-8GB RAM
```

Pull Mistral for 8-16 GB RAM systems:
```bash
ollama pull mistral    # ~4.1GB, good for 8-16GB RAM
```

Pull Llama 3 for 16 GB+ RAM systems:
```bash
ollama pull llama3     # ~4.7GB, good for 16GB+ RAM
```

### Via GGUF (Direct)

Download from Hugging Face and place in `models/`:

| Model | Size | Quality | Source |
|-------|------|---------|--------|
| Phi-2 Q4_K_M | 1.7 GB | Good for simple tasks | TheBloke/phi-2-GGUF |
| Mistral-7B-Instruct Q4_K_M | 4.4 GB | Best balance | TheBloke/Mistral-7B-Instruct-v0.2-GGUF |
| Mistral-7B-Instruct Q5_K_M | 5.1 GB | Higher quality | TheBloke/Mistral-7B-Instruct-v0.2-GGUF |
| Llama-3-8B-Instruct Q4_K_M | 4.7 GB | Strong reasoning | Meta (via TheBloke) |

### Choosing Quantization Level

- **Q4_K_M**: Best starting point. 4-bit with k-quant optimization.
- **Q5_K_M**: Use if you have extra RAM. Noticeable quality improvement.
- **Q8_0**: Use if RAM is not a constraint. Near-lossless quality.
- **Q3_K_M / Q2_K**: Only if RAM is extremely limited.

## Embedding Models

| Model | Dimension | Size | Quality |
|-------|-----------|------|---------|
| all-MiniLM-L6-v2 | 384 | ~80 MB | Good, fast, recommended default |
| all-mpnet-base-v2 | 768 | ~420 MB | Better quality, more RAM |
| BAAI/bge-base-en-v1.5 | 768 | ~440 MB | Best retrieval quality |

For most use cases, `all-MiniLM-L6-v2` provides excellent results at minimal resource cost.

## Memory Planning

When running both LLM and embedding model simultaneously:

```
Total RAM needed = LLM model size + Embedding model (~0.5GB) + OS overhead (~2GB) + Context buffer
```

Example for Mistral-7B Q4_K_M with 4096 context:
```
4.4 GB (model) + 0.5 GB (embeddings) + 2 GB (OS) + 1 GB (context) = ~8 GB minimum
```

## References

- **Ollama Model Library** - [ollama.com](https://ollama.com/)
- **Hugging Face Model Hub** - [Browse Models](https://huggingface.co/models) | [Downloading Models](https://huggingface.co/docs/hub/en/models-downloading)
- **Sentence Transformers Pretrained Models** - [SBERT.net Model List](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html) | [Hugging Face Collection](https://huggingface.co/sentence-transformers)
- **GGUF Quantization Types** - [K-quants PR #1684](https://github.com/ggml-org/llama.cpp/pull/1684) | [Quantization Discussion](https://github.com/ggml-org/llama.cpp/discussions/2094)
- **GGUF on Hugging Face** - [Using GGUF with llama.cpp](https://huggingface.co/docs/hub/en/gguf-llamacpp)
