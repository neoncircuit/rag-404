"""
Module 1 Demo: Quantization Fundamentals.

Demonstrates how quantization reduces model size while preserving quality.
Run with: python examples/quantization_demo.py
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np

from src.quantization.fundamentals import (
    demonstrate_precision_types,
    quantize_tensor,
    dequantize_tensor,
    measure_quantization_error,
    format_comparison_table,
)
from src.quantization.benchmark import (
    compare_quantization_quality,
    generate_benchmark_report,
)


def main():
    print("=" * 60)
    print("  Quantization Fundamentals Demo")
    print("=" * 60)

    # 1. Precision types
    print("\n--- Precision Types ---")
    precisions = demonstrate_precision_types()
    for name, info in precisions.items():
        print(
            f"  {name:<20} {info['bytes_per_param']} bytes/param  "
            f"| {info['description']}"
        )

    # 2. Model size comparison for a 7B model
    print(format_comparison_table(7_000_000_000, "Llama-2/Mistral"))

    # 3. Quantization roundtrip demo
    print("\n--- Quantization Roundtrip ---")
    np.random.seed(42)
    # Simulate model weights (normal distribution, typical for transformer layers)
    weights = np.random.randn(1000).astype(np.float32) * 0.02

    print(f"  Original tensor: {weights.shape}, dtype={weights.dtype}")
    print(f"  Range: [{weights.min():.6f}, {weights.max():.6f}]")

    for bits in [8, 5, 4, 3, 2]:
        quantized, scale, zero_point = quantize_tensor(weights, bits)
        reconstructed = dequantize_tensor(quantized, scale, zero_point)
        errors = measure_quantization_error(weights, reconstructed)

        print(
            f"\n  {bits}-bit: MSE={errors['mse']:.8f}, "
            f"Cosine Sim={errors['cosine_similarity']:.6f}, "
            f"SNR={errors['snr_db']:.1f} dB"
        )

    # 4. Full quality comparison report
    print("\n--- Quality Comparison Report ---")
    results = compare_quantization_quality(weights)
    print(generate_benchmark_report(results))

    # 5. Memory savings summary
    print("\n--- Memory Savings ---")
    param_count = 7_000_000_000
    fp32_gb = param_count * 4 / (1024**3)
    q4_gb = param_count * 0.5 / (1024**3)
    print(f"  A 7B parameter model:")
    print(f"    FP32: {fp32_gb:.1f} GB")
    print(f"    INT4: {q4_gb:.1f} GB")
    print(f"    Savings: {(1 - q4_gb / fp32_gb) * 100:.0f}% reduction")
    print(f"\n  This is why quantization matters for offline AI!")


if __name__ == "__main__":
    main()
