"""
Quantization fundamentals: understand how quantization enables local LLM inference.

This module provides educational implementations of quantization concepts,
demonstrating how reducing numerical precision dramatically reduces model
memory requirements while preserving acceptable quality.
"""

import numpy as np


# Reference table for GGUF quantization types used by llama.cpp
GGUF_QUANTIZATION_TYPES = {
    "F32": {
        "bits": 32,
        "description": "Full 32-bit floating point (no quantization)",
        "quality": "Baseline",
        "speed": "Slowest",
    },
    "F16": {
        "bits": 16,
        "description": "Half-precision floating point",
        "quality": "Near-lossless",
        "speed": "Fast with GPU",
    },
    "Q8_0": {
        "bits": 8,
        "description": "8-bit quantization, round-to-nearest",
        "quality": "Very good, nearly indistinguishable from F16",
        "speed": "Fast",
    },
    "Q5_K_M": {
        "bits": 5,
        "description": "5-bit k-quant (medium), mixed precision per block",
        "quality": "Good, recommended for quality-sensitive tasks",
        "speed": "Fast",
    },
    "Q4_K_M": {
        "bits": 4,
        "description": "4-bit k-quant (medium), best balance of size and quality",
        "quality": "Good for most tasks, slight quality loss on complex reasoning",
        "speed": "Fastest",
    },
    "Q4_0": {
        "bits": 4,
        "description": "4-bit quantization, basic round-to-nearest",
        "quality": "Acceptable, noticeable quality loss on nuanced tasks",
        "speed": "Fastest",
    },
    "Q3_K_M": {
        "bits": 3,
        "description": "3-bit k-quant (medium), aggressive compression",
        "quality": "Reduced, best for simple tasks only",
        "speed": "Fastest",
    },
    "Q2_K": {
        "bits": 2,
        "description": "2-bit k-quant, extreme compression",
        "quality": "Significantly reduced, experimental",
        "speed": "Fastest",
    },
}


def demonstrate_precision_types() -> dict:
    """
    Show memory footprint of different numerical precision types.

    Returns:
        Dictionary mapping precision type to its properties.
    """
    sample_value = np.float32(3.14159265358979)

    precisions = {
        "FP32 (float32)": {
            "bytes_per_param": 4,
            "numpy_dtype": np.float32,
            "stored_value": float(np.float32(sample_value)),
            "description": "Standard 32-bit float, full precision",
        },
        "FP16 (float16)": {
            "bytes_per_param": 2,
            "numpy_dtype": np.float16,
            "stored_value": float(np.float16(sample_value)),
            "description": "Half precision, minimal quality loss",
        },
        "INT8": {
            "bytes_per_param": 1,
            "numpy_dtype": np.int8,
            "stored_value": int(np.int8(3)),
            "description": "8-bit integer, requires scale/zero-point",
        },
        "INT4": {
            "bytes_per_param": 0.5,
            "numpy_dtype": None,  # No native numpy INT4
            "stored_value": 3,
            "description": "4-bit integer, aggressive compression",
        },
    }

    return precisions


def quantize_tensor(
    tensor: np.ndarray, bits: int = 8
) -> tuple[np.ndarray, float, float]:
    """
    Quantize a floating-point tensor to a lower bit-width using min-max scaling.

    This implements affine (asymmetric) quantization:
        quantized = round((value - zero_point) / scale)

    Args:
        tensor: Input floating-point tensor.
        bits: Target bit-width (2, 3, 4, 5, or 8).

    Returns:
        Tuple of (quantized_tensor, scale, zero_point).
    """
    if bits not in (2, 3, 4, 5, 8):
        raise ValueError(f"Unsupported bit-width: {bits}. Use 2, 3, 4, 5, or 8.")

    qmin = 0
    qmax = (2**bits) - 1

    tensor_min = float(tensor.min())
    tensor_max = float(tensor.max())

    # Compute scale and zero point
    scale = (tensor_max - tensor_min) / (qmax - qmin)
    if scale == 0:
        scale = 1.0  # Avoid division by zero for constant tensors
    zero_point = tensor_min

    # Quantize
    quantized = np.clip(
        np.round((tensor - zero_point) / scale), qmin, qmax
    ).astype(np.uint8 if bits == 8 else np.int32)

    return quantized, scale, zero_point


def dequantize_tensor(
    quantized: np.ndarray, scale: float, zero_point: float
) -> np.ndarray:
    """
    Dequantize a tensor back to floating point.

    Args:
        quantized: Quantized integer tensor.
        scale: Scale factor from quantization.
        zero_point: Zero point from quantization.

    Returns:
        Dequantized floating-point tensor.
    """
    return (quantized.astype(np.float32) * scale) + zero_point


def measure_quantization_error(
    original: np.ndarray, reconstructed: np.ndarray
) -> dict:
    """
    Measure the error introduced by quantization.

    Args:
        original: Original floating-point tensor.
        reconstructed: Dequantized (reconstructed) tensor.

    Returns:
        Dictionary with error metrics.
    """
    diff = original.astype(np.float64) - reconstructed.astype(np.float64)

    # Mean Squared Error
    mse = float(np.mean(diff**2))

    # Mean Absolute Error
    mae = float(np.mean(np.abs(diff)))

    # Max Absolute Error
    max_error = float(np.max(np.abs(diff)))

    # Signal-to-Noise Ratio (dB)
    signal_power = float(np.mean(original.astype(np.float64) ** 2))
    noise_power = mse
    if noise_power > 0 and signal_power > 0:
        snr_db = 10 * np.log10(signal_power / noise_power)
    else:
        snr_db = float("inf")

    # Cosine Similarity
    orig_flat = original.flatten().astype(np.float64)
    recon_flat = reconstructed.flatten().astype(np.float64)
    dot_product = np.dot(orig_flat, recon_flat)
    norm_orig = np.linalg.norm(orig_flat)
    norm_recon = np.linalg.norm(recon_flat)
    if norm_orig > 0 and norm_recon > 0:
        cosine_sim = float(dot_product / (norm_orig * norm_recon))
    else:
        cosine_sim = 1.0

    return {
        "mse": mse,
        "mae": mae,
        "max_error": max_error,
        "snr_db": float(snr_db),
        "cosine_similarity": cosine_sim,
    }


def estimate_model_size(param_count: int, bits: int = 16) -> dict:
    """
    Estimate model memory requirements at different quantization levels.

    Args:
        param_count: Number of model parameters (e.g., 7_000_000_000 for a 7B model).
        bits: Bits per parameter.

    Returns:
        Dictionary with size estimates in various units.
    """
    bytes_total = param_count * (bits / 8)
    kb = bytes_total / 1024
    mb = kb / 1024
    gb = mb / 1024

    return {
        "param_count": param_count,
        "bits_per_param": bits,
        "bytes": bytes_total,
        "megabytes": round(mb, 1),
        "gigabytes": round(gb, 2),
    }


def compare_model_sizes(param_count: int) -> list[dict]:
    """
    Compare model sizes across all common quantization levels.

    Args:
        param_count: Number of model parameters.

    Returns:
        List of size estimates for each quantization type.
    """
    results = []
    for name, info in GGUF_QUANTIZATION_TYPES.items():
        size = estimate_model_size(param_count, info["bits"])
        results.append({
            "quantization": name,
            "bits": info["bits"],
            "size_gb": size["gigabytes"],
            "description": info["description"],
            "quality": info["quality"],
        })
    return results


def format_comparison_table(param_count: int, model_name: str = "Model") -> str:
    """
    Format a human-readable comparison table of model sizes.

    Args:
        param_count: Number of model parameters.
        model_name: Display name for the model.

    Returns:
        Formatted string table.
    """
    comparisons = compare_model_sizes(param_count)

    header = f"\n{'Quantization':<14} {'Bits':>4} {'Size (GB)':>10} {'Quality':<45}"
    separator = "-" * len(header)

    lines = [f"\n{model_name} ({param_count / 1e9:.0f}B parameters)", separator, header, separator]

    for c in comparisons:
        lines.append(
            f"{c['quantization']:<14} {c['bits']:>4} {c['size_gb']:>10.2f} {c['quality']:<45}"
        )

    lines.append(separator)
    return "\n".join(lines)
