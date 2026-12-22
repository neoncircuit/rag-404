# Module 1: Quantization Fundamentals

## Overview

Quantization is the technique that makes running large language models on consumer hardware possible. By reducing the numerical precision of model weights from 32-bit floating point to 4-bit integers, we can shrink a 7B parameter model from ~28GB to ~4GB -- fitting it in the RAM of a standard laptop.

## Why Quantization Matters for Privacy

Cloud-based AI services exist partly because running full-precision models requires expensive server hardware. Quantization breaks this assumption: a properly quantized model running on your laptop produces results that are 95-99% as good as the full-precision version, with zero data leaving your machine.

## The Math

### Affine Quantization

The simplest quantization scheme maps floating-point values to integers:

```
quantized_value = round((float_value - zero_point) / scale)

where:
  scale = (max_value - min_value) / (2^bits - 1)
  zero_point = min_value
```

To reconstruct (dequantize):
```
float_value = quantized_value * scale + zero_point
```

### Precision Types

| Type | Bytes/Param | Range | Use Case |
|------|------------|-------|----------|
| FP32 | 4 | ±3.4×10³⁸ | Training, baseline |
| FP16 | 2 | ±65,504 | GPU inference |
| INT8 | 1 | 0-255 | Good quality, 4x compression |
| INT4 | 0.5 | 0-15 | Best compression, slight quality loss |

### Memory Impact

For a 7B parameter model (like Mistral-7B):

| Quantization | Size | RAM Needed | Quality |
|-------------|------|-----------|---------|
| FP32 | 26.0 GB | 28+ GB | Baseline |
| FP16 | 13.0 GB | 15+ GB | Near-lossless |
| Q8_0 | 6.5 GB | 8+ GB | Very good |
| Q5_K_M | 4.6 GB | 6+ GB | Good |
| Q4_K_M | 3.3 GB | 5+ GB | Good for most tasks |
| Q4_0 | 3.3 GB | 5+ GB | Acceptable |
| Q3_K_M | 2.4 GB | 4+ GB | Reduced quality |

## GGUF Format

GGUF (GPT-Generated Unified Format) is the standard format for quantized models used by llama.cpp. Key features:

- **Self-contained**: Model weights, tokenizer, and metadata in one file
- **Multiple quantization types**: K-quants use per-block mixed precision for better quality
- **Streaming-friendly**: Can memory-map the file, loading only needed blocks

### K-Quants vs Standard Quants

Standard quantization (Q4_0, Q8_0) applies the same bit-width uniformly. K-quants (Q4_K_M, Q5_K_S) use mixed precision:

- **Attention layers**: Higher precision (more important for quality)
- **Feed-forward layers**: Lower precision (more redundant)
- **Result**: Better quality at the same average bit-width

The suffix indicates size: S (small/fewer high-precision layers), M (medium), L (large/more high-precision layers).

## Measuring Quantization Quality

Key metrics:

- **MSE (Mean Squared Error)**: Average squared difference between original and reconstructed weights
- **Cosine Similarity**: How well the direction of weight vectors is preserved (1.0 = perfect)
- **SNR (Signal-to-Noise Ratio)**: Higher dB = less quantization noise
- **Perplexity**: Language modeling metric -- lower = better text generation quality

## Hardware Requirements

| RAM | Recommended Model | Quantization |
|-----|------------------|-------------|
| 4 GB | Phi-2 (2.7B) | Q4_K_M |
| 8 GB | Mistral-7B | Q4_K_M |
| 16 GB | Mistral-7B | Q5_K_M or Q8_0 |
| 32 GB | Llama-3-8B | Q8_0 or multiple models |

## Code Reference

- `src/quantization/fundamentals.py` - Core quantization functions
- `src/quantization/benchmark.py` - Benchmarking tools
- `examples/quantization_demo.py` - Standalone demo script
- `notebooks/model_experimentation.ipynb` - Interactive exploration

## Try It

Run the standalone quantization demo (run inside `apps/backend-py/`):
```bash
python examples/quantization_demo.py
```

## References

- **GGUF Specification** - [ggml-org/ggml: GGUF Format Spec](https://github.com/ggml-org/ggml/blob/master/docs/gguf.md)
- **K-Quants (original PR)** - [llama.cpp PR #1684: k-quants](https://github.com/ggml-org/llama.cpp/pull/1684) — introduced Q2_K through Q6_K mixed-precision types
- **K-Quants improvements** - [llama.cpp PR #2707](https://github.com/ggml-org/llama.cpp/pull/2707)
- **llama.cpp** - [Official Repository](https://github.com/ggml-org/llama.cpp)
- **GGUF on Hugging Face** - [Using GGUF with llama.cpp](https://huggingface.co/docs/hub/en/gguf-llamacpp)
- **Hugging Face Model Hub** - [Browse quantized models](https://huggingface.co/models)
