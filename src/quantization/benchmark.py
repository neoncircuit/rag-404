"""
Benchmarking tools for comparing quantized model performance.

Provides utilities to measure inference speed, memory usage, and output
quality across different quantization levels.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import psutil

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class BenchmarkResult:
    """
    Results from a single benchmark run.
    """

    model_name: str
    quantization: str
    tokens_per_second: float = 0.0
    time_to_first_token_ms: float = 0.0
    total_time_ms: float = 0.0
    peak_memory_mb: float = 0.0
    tokens_generated: int = 0
    output_text: str = ""


@dataclass
class BenchmarkReport:
    """
    Aggregated benchmark report across multiple runs.
    """

    results: list[BenchmarkResult] = field(default_factory=list)

    def add(self, result: BenchmarkResult) -> None:
        """
        Add a benchmark result to the report.

        Args:
            result: BenchmarkResult to add to the report.
        """
        self.results.append(result)

    def to_markdown(self) -> str:
        """
        Format results as a markdown table.

        Returns:
            Markdown-formatted string table of benchmark results.
        """
        if not self.results:
            return "No benchmark results."

        header = (
            f"| {'Model':<25} | {'Quant':<8} | {'Tok/s':>6} | "
            f"{'TTFT (ms)':>10} | {'Total (ms)':>10} | {'RAM (MB)':>9} |"
        )
        separator = f"|{'-' * 27}|{'-' * 10}|{'-' * 8}|{'-' * 12}|{'-' * 12}|{'-' * 11}|"

        lines = [header, separator]
        for r in self.results:
            lines.append(
                f"| {r.model_name:<25} | {r.quantization:<8} | "
                f"{r.tokens_per_second:>6.1f} | {r.time_to_first_token_ms:>10.1f} | "
                f"{r.total_time_ms:>10.1f} | {r.peak_memory_mb:>9.0f} |"
            )

        return "\n".join(lines)


def benchmark_inference(
    generate_fn: Callable[[str, int], str],
    prompt: str,
    model_name: str = "unknown",
    quantization: str = "unknown",
    n_runs: int = 3,
    max_tokens: int = 100,
) -> BenchmarkResult:
    """
    Benchmark a model's inference performance.

    Args:
        generate_fn: Callable that takes (prompt, max_tokens) and returns generated text.
        prompt: Input prompt for generation.
        model_name: Display name for the model.
        quantization: Quantization level identifier.
        n_runs: Number of runs to average over.
        max_tokens: Maximum tokens to generate per run.

    Returns:
        BenchmarkResult with averaged metrics.
    """
    times = []
    token_counts = []
    last_output = ""

    for i in range(n_runs):
        logger.info(f"Benchmark run {i + 1}/{n_runs} for {model_name} ({quantization})")

        start = time.perf_counter()
        output = generate_fn(prompt, max_tokens)
        elapsed = time.perf_counter() - start

        times.append(elapsed)
        # Rough token estimate: ~4 chars per token
        tokens = max(1, len(output) // 4)
        token_counts.append(tokens)
        last_output = output

    avg_time = sum(times) / len(times)
    avg_tokens = sum(token_counts) / len(token_counts)

    return BenchmarkResult(
        model_name=model_name,
        quantization=quantization,
        tokens_per_second=avg_tokens / avg_time if avg_time > 0 else 0,
        total_time_ms=avg_time * 1000,
        tokens_generated=int(avg_tokens),
        output_text=last_output,
    )


def benchmark_memory() -> dict:
    """
    Measure current system memory usage.

    Returns:
        Dictionary with memory metrics in MB.
    """
    mem = psutil.virtual_memory()
    process = psutil.Process()
    process_mem = process.memory_info()

    return {
        "system_total_mb": mem.total / (1024 * 1024),
        "system_available_mb": mem.available / (1024 * 1024),
        "system_used_percent": mem.percent,
        "process_rss_mb": process_mem.rss / (1024 * 1024),
        "process_vms_mb": process_mem.vms / (1024 * 1024),
    }


def compare_quantization_quality(
    original_tensor: np.ndarray, bit_widths: list[int] | None = None
) -> list[dict]:
    """
    Compare quantization quality across different bit-widths.

    Args:
        original_tensor: Tensor to quantize and compare.
        bit_widths: List of bit-widths to test. Defaults to [2, 3, 4, 5, 8].

    Returns:
        List of dicts with error metrics for each bit-width.
    """
    from src.quantization.fundamentals import (
        quantize_tensor,
        dequantize_tensor,
        measure_quantization_error,
    )

    if bit_widths is None:
        bit_widths = [2, 3, 4, 5, 8]

    results = []
    for bits in bit_widths:
        quantized, scale, zero_point = quantize_tensor(original_tensor, bits)
        reconstructed = dequantize_tensor(quantized, scale, zero_point)
        errors = measure_quantization_error(original_tensor, reconstructed)

        results.append({
            "bits": bits,
            "compression_ratio": f"{32 / bits:.1f}x",
            **errors,
        })

    return results


def generate_benchmark_report(results: list[dict]) -> str:
    """
    Format quantization comparison results as a readable report.

    Args:
        results: Output from compare_quantization_quality().

    Returns:
        Formatted string report.
    """
    header = (
        f"| {'Bits':>4} | {'Compression':>11} | {'MSE':>12} | "
        f"{'MAE':>10} | {'Cosine Sim':>10} | {'SNR (dB)':>9} |"
    )
    separator = (
        f"|{'-' * 6}|{'-' * 13}|{'-' * 14}|"
        f"{'-' * 12}|{'-' * 12}|{'-' * 11}|"
    )

    lines = ["Quantization Quality Comparison", "=" * 40, "", header, separator]

    for r in results:
        lines.append(
            f"| {r['bits']:>4} | {r['compression_ratio']:>11} | "
            f"{r['mse']:>12.8f} | {r['mae']:>10.6f} | "
            f"{r['cosine_similarity']:>10.6f} | {r['snr_db']:>9.2f} |"
        )

    return "\n".join(lines)
