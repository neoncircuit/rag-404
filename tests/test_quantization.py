"""
Tests for Module 1: Quantization Fundamentals.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.quantization.benchmark import (
    BenchmarkReport,
    BenchmarkResult,
    benchmark_memory,
    compare_quantization_quality,
    generate_benchmark_report,
)
from src.quantization.fundamentals import (
    GGUF_QUANTIZATION_TYPES,
    compare_model_sizes,
    demonstrate_precision_types,
    dequantize_tensor,
    estimate_model_size,
    format_comparison_table,
    measure_quantization_error,
    quantize_tensor,
)


class TestPrecisionTypes:
    def test_returns_all_types(self):
        result = demonstrate_precision_types()
        assert "FP32 (float32)" in result
        assert "FP16 (float16)" in result
        assert "INT8" in result
        assert "INT4" in result

    def test_bytes_per_param(self):
        result = demonstrate_precision_types()
        assert result["FP32 (float32)"]["bytes_per_param"] == 4
        assert result["FP16 (float16)"]["bytes_per_param"] == 2
        assert result["INT8"]["bytes_per_param"] == 1
        assert result["INT4"]["bytes_per_param"] == 0.5


class TestQuantization:
    @pytest.fixture
    def sample_tensor(self):
        np.random.seed(42)
        return np.random.randn(100).astype(np.float32) * 0.02

    @pytest.mark.parametrize("bits", [2, 3, 4, 5, 8])
    def test_roundtrip(self, sample_tensor, bits):
        quantized, scale, zero_point = quantize_tensor(sample_tensor, bits)
        reconstructed = dequantize_tensor(quantized, scale, zero_point)

        # Reconstructed should be close to original
        assert reconstructed.shape == sample_tensor.shape
        assert reconstructed.dtype == np.float32

    @pytest.mark.parametrize("bits", [2, 3, 4, 5, 8])
    def test_quantized_range(self, sample_tensor, bits):
        quantized, _, _ = quantize_tensor(sample_tensor, bits)
        assert quantized.min() >= 0
        assert quantized.max() <= (2**bits) - 1

    def test_higher_bits_less_error(self, sample_tensor):
        errors = {}
        for bits in [2, 4, 8]:
            quantized, scale, zp = quantize_tensor(sample_tensor, bits)
            reconstructed = dequantize_tensor(quantized, scale, zp)
            error = measure_quantization_error(sample_tensor, reconstructed)
            errors[bits] = error["mse"]

        assert errors[8] < errors[4] < errors[2]

    def test_invalid_bits_raises(self, sample_tensor):
        with pytest.raises(ValueError, match="Unsupported bit-width"):
            quantize_tensor(sample_tensor, bits=6)

    def test_constant_tensor(self):
        constant = np.ones(50, dtype=np.float32) * 3.14
        quantized, scale, zp = quantize_tensor(constant, bits=8)
        reconstructed = dequantize_tensor(quantized, scale, zp)
        np.testing.assert_allclose(reconstructed, constant, atol=0.1)


class TestErrorMetrics:
    def test_perfect_reconstruction(self):
        tensor = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        errors = measure_quantization_error(tensor, tensor)
        assert errors["mse"] == 0.0
        assert errors["mae"] == 0.0
        assert errors["cosine_similarity"] == pytest.approx(1.0)

    def test_error_metrics_keys(self):
        a = np.array([1.0, 2.0], dtype=np.float32)
        b = np.array([1.1, 2.1], dtype=np.float32)
        errors = measure_quantization_error(a, b)
        assert "mse" in errors
        assert "mae" in errors
        assert "max_error" in errors
        assert "snr_db" in errors
        assert "cosine_similarity" in errors


class TestModelSizeEstimation:
    def test_7b_fp32(self):
        result = estimate_model_size(7_000_000_000, bits=32)
        assert result["gigabytes"] == pytest.approx(26.08, abs=0.1)

    def test_7b_q4(self):
        result = estimate_model_size(7_000_000_000, bits=4)
        assert result["gigabytes"] == pytest.approx(3.26, abs=0.1)

    def test_compare_model_sizes(self):
        results = compare_model_sizes(7_000_000_000)
        assert len(results) == len(GGUF_QUANTIZATION_TYPES)
        # FP32 should be largest
        assert results[0]["size_gb"] > results[-1]["size_gb"]

    def test_format_comparison_table(self):
        table = format_comparison_table(7_000_000_000, "Test Model")
        assert "Test Model" in table
        assert "7B parameters" in table
        assert "Q4_K_M" in table


class TestGGUFTypes:
    def test_all_types_have_required_fields(self):
        for name, info in GGUF_QUANTIZATION_TYPES.items():
            assert "bits" in info, f"{name} missing 'bits'"
            assert "description" in info, f"{name} missing 'description'"
            assert "quality" in info, f"{name} missing 'quality'"

    def test_bits_decreasing(self):
        types = list(GGUF_QUANTIZATION_TYPES.values())
        bits = [t["bits"] for t in types]
        # Generally decreasing (F32 > F16 > Q8 > ... > Q2)
        assert bits[0] > bits[-1]


class TestBenchmark:
    def test_benchmark_memory(self):
        mem = benchmark_memory()
        assert mem["system_total_mb"] > 0
        assert mem["system_available_mb"] > 0
        assert 0 <= mem["system_used_percent"] <= 100

    def test_compare_quantization_quality(self):
        np.random.seed(42)
        tensor = np.random.randn(500).astype(np.float32)
        results = compare_quantization_quality(tensor)
        assert len(results) == 5  # Default [2, 3, 4, 5, 8]
        # 8-bit should have lowest MSE
        assert results[-1]["mse"] < results[0]["mse"]

    def test_generate_benchmark_report(self):
        np.random.seed(42)
        tensor = np.random.randn(100).astype(np.float32)
        results = compare_quantization_quality(tensor)
        report = generate_benchmark_report(results)
        assert "Quantization Quality Comparison" in report
        assert "MSE" in report

    def test_benchmark_report_markdown(self):
        report = BenchmarkReport()
        report.add(
            BenchmarkResult(
                model_name="test-model",
                quantization="Q4_K_M",
                tokens_per_second=10.5,
                total_time_ms=1000.0,
                peak_memory_mb=4096.0,
            )
        )
        md = report.to_markdown()
        assert "test-model" in md
        assert "Q4_K_M" in md
