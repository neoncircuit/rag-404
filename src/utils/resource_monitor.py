"""
System resource monitoring for local model inference.
"""

import functools
import time
from collections.abc import Callable
from typing import Any

import psutil

from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_system_memory() -> dict:
    """
    Get current system memory usage.

    Returns:
        Dict with memory info in MB.
    """
    mem = psutil.virtual_memory()
    return {
        "total_mb": round(mem.total / (1024**2)),
        "available_mb": round(mem.available / (1024**2)),
        "used_mb": round(mem.used / (1024**2)),
        "used_percent": mem.percent,
        "total_gb": round(mem.total / (1024**3), 1),
        "available_gb": round(mem.available / (1024**3), 1),
    }


def get_gpu_memory() -> dict | None:
    """
    Get GPU memory info if available.

    Returns:
        Dict with GPU memory info, or None if no GPU.
    """
    try:
        import subprocess

        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=memory.total,memory.used,memory.free",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split(", ")
            return {
                "total_mb": int(parts[0]),
                "used_mb": int(parts[1]),
                "free_mb": int(parts[2]),
            }
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError, IndexError):
        pass
    return None


def monitor_inference(func: Callable) -> Callable:
    """
    Decorator that logs memory usage and timing for a function call.

    Args:
        func: The function to wrap with monitoring.

    Returns:
        Wrapped function that logs memory usage and timing.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        process = psutil.Process()

        mem_before = process.memory_info().rss / (1024**2)
        start = time.perf_counter()

        result = func(*args, **kwargs)

        elapsed = time.perf_counter() - start
        mem_after = process.memory_info().rss / (1024**2)

        logger.info(
            f"{func.__name__}: {elapsed:.2f}s, "
            f"RAM: {mem_before:.0f}MB -> {mem_after:.0f}MB "
            f"(delta: {mem_after - mem_before:+.0f}MB)"
        )
        return result

    return wrapper


def check_model_fits(model_size_gb: float, overhead_gb: float = 1.5) -> bool:
    """
    Check if a model will fit in available memory.

    Args:
        model_size_gb: Model size in GB.
        overhead_gb: Additional overhead for inference.

    Returns:
        True if the model should fit.
    """
    mem = get_system_memory()
    required_gb = model_size_gb + overhead_gb
    fits = mem["available_gb"] >= required_gb

    if not fits:
        logger.warning(f"Model may not fit: needs {required_gb:.1f}GB, only {mem['available_gb']:.1f}GB available")

    return fits
