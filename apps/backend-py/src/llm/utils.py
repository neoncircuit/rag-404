"""
LLM utility functions for model management and validation.
"""

from pathlib import Path

import psutil

from config import resolve_path
from src.llm.base import LocalLLMBase
from src.utils.logger import get_logger

logger = get_logger(__name__)


def validate_gguf(file_path: str) -> bool:
    """
    Validate that a file is a valid GGUF model.

    Args:
        file_path: Path to the file to validate.

    Returns:
        True if the file has valid GGUF magic bytes.
    """
    path = Path(file_path)
    if not path.exists():
        return False
    if path.stat().st_size < 4:
        return False

    with open(path, "rb") as f:
        magic = f.read(4)
    return magic == b"GGUF"


def list_available_models(models_dir: str = "models/") -> list[dict]:
    """
    Scan a directory for available GGUF model files.

    Args:
        models_dir: Directory to scan.

    Returns:
        List of dicts with model info.
    """
    models_path = resolve_path(models_dir)
    if not models_path.exists():
        return []

    models = []
    for gguf_file in models_path.glob("*.gguf"):
        size_bytes = gguf_file.stat().st_size
        models.append(
            {
                "name": gguf_file.stem,
                "path": str(gguf_file),
                "size_bytes": size_bytes,
                "size_gb": round(size_bytes / (1024**3), 2),
                "valid": validate_gguf(str(gguf_file)),
            }
        )

    return sorted(models, key=lambda m: m["name"])


def list_ollama_models(host: str = "http://localhost:11434") -> list[dict]:
    """
    List models available in the local Ollama instance.

    Args:
        host: Ollama server URL.

    Returns:
        List of dicts with model info.
    """
    try:
        import ollama

        client = ollama.Client(host=host)
        response = client.list()
        return [
            {
                "name": m.model,
                "size_bytes": m.size,
                "size_gb": round(m.size / (1024**3), 2) if m.size else 0,
            }
            for m in response.models
        ]
    except Exception as e:
        logger.warning(f"Could not list Ollama models: {e}")
        return []


def detect_gpu_layers() -> int:
    """
    Auto-detect available GPU and suggest n_gpu_layers.

    Returns:
        Suggested number of GPU layers (0 if no GPU detected).
    """
    try:
        import subprocess

        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            vram_mb = int(result.stdout.strip().split("\n")[0])
            # Rough heuristic: each GPU layer needs ~100-200MB for a 7B model
            suggested = min(vram_mb // 150, 35)
            logger.info(f"GPU detected: {vram_mb}MB VRAM, suggesting {suggested} layers")
            return suggested
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError):
        pass

    return 0


def get_recommended_context_size(available_ram_gb: float | None = None) -> int:
    """
    Suggest an appropriate context window size based on available RAM.

    Args:
        available_ram_gb: Available RAM in GB. Auto-detected if None.

    Returns:
        Recommended context size in tokens.
    """
    if available_ram_gb is None:
        available_ram_gb = psutil.virtual_memory().available / (1024**3)

    if available_ram_gb >= 32:
        return 8192
    elif available_ram_gb >= 16:
        return 4096
    elif available_ram_gb >= 8:
        return 2048
    else:
        return 1024


def create_client(backend: str = "ollama", **kwargs) -> LocalLLMBase:
    """
    Factory function to create the appropriate LLM client.

    Args:
        backend: "ollama" or "llama_cpp".
        **kwargs: Backend-specific configuration.

    Returns:
        An instance of LocalLLMBase.
    """
    if backend == "ollama":
        from src.llm.ollama_client import OllamaClient

        host = kwargs.get("host", "http://localhost:11434")
        return OllamaClient(host=host)
    elif backend == "llama_cpp":
        from src.llm.llama_cpp_client import LlamaCppClient

        return LlamaCppClient(
            n_ctx=kwargs.get("n_ctx", 4096),
            n_gpu_layers=kwargs.get("n_gpu_layers", 0),
            n_threads=kwargs.get("n_threads"),
            verbose=kwargs.get("verbose", False),
        )
    else:
        raise ValueError(f"Unknown backend: {backend}. Use 'ollama' or 'llama_cpp'.")
