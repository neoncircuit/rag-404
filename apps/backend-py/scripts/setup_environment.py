"""
Environment validation script.

Checks Python version, installed dependencies, available models, and system resources.
Run with: python scripts/setup_environment.py
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import resolve_path


def check_python():
    """
    Check Python version.

    Returns:
        True if Python version is 3.10 or higher, False otherwise.
    """
    version = sys.version_info
    print(f"Python: {version.major}.{version.minor}.{version.micro}", end=" ")
    if version >= (3, 10):
        print("[OK]")
        return True
    else:
        print("[FAIL - need 3.10+]")
        return False


def check_dependencies():
    """
    Check that all required packages are installed.

    Returns:
        True if all required packages are importable, False otherwise.
    """
    packages = {
        "llama_cpp": "llama-cpp-python",
        "ollama": "ollama",
        "sentence_transformers": "sentence-transformers",
        "chromadb": "chromadb",
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "pypdf": "pypdf",
        "docx": "python-docx",
        "yaml": "pyyaml",
        "psutil": "psutil",
        "numpy": "numpy",
        "matplotlib": "matplotlib",
        "pytest": "pytest",
    }

    all_ok = True
    for module, pip_name in packages.items():
        try:
            importlib.import_module(module)
            print(f"  {pip_name:<25} [OK]")
        except ImportError:
            print(f"  {pip_name:<25} [MISSING] pip install {pip_name}")
            all_ok = False

    return all_ok


def check_ollama():
    """
    Check if Ollama is available and running.

    Returns:
        True if Ollama is reachable and listing models, False otherwise.
    """
    try:
        import ollama

        client = ollama.Client()
        models = client.list()
        model_names = [m.model for m in models.models]
        print(f"Ollama: running, {len(model_names)} models available")
        for name in model_names[:5]:
            print(f"  - {name}")
        return True
    except Exception as e:
        print(f"Ollama: not available ({e})")
        print("  Start with: ollama serve")
        return False


def check_models():
    """
    Check for available GGUF models.

    Returns:
        True if GGUF model files are found in the models directory, False otherwise.
    """
    models_dir = resolve_path("models")
    if not models_dir.exists():
        print("Models directory: not found (will be created)")
        return False

    gguf_files = list(models_dir.glob("*.gguf"))
    if gguf_files:
        print(f"GGUF models: {len(gguf_files)} found")
        for f in gguf_files:
            size_gb = f.stat().st_size / (1024**3)
            print(f"  - {f.name} ({size_gb:.1f} GB)")
        return True
    else:
        print("GGUF models: none found in models/")
        return False


def check_system():
    """
    Check system resources.
    """
    import psutil

    mem = psutil.virtual_memory()
    print(f"RAM: {mem.total / (1024**3):.1f} GB total, {mem.available / (1024**3):.1f} GB available")
    print(f"CPU cores: {psutil.cpu_count()}")

    # Check GPU
    try:
        import subprocess

        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            print(f"GPU: {result.stdout.strip()}")
        else:
            print("GPU: not detected (CPU-only mode)")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("GPU: not detected (CPU-only mode)")


def main():
    print("=" * 60)
    print("  RAG-404 Environment Check")
    print("=" * 60)

    print("\n--- Python ---")
    check_python()

    print("\n--- Dependencies ---")
    check_dependencies()

    print("\n--- Ollama ---")
    check_ollama()

    print("\n--- Models ---")
    check_models()

    print("\n--- System Resources ---")
    check_system()

    print("\n" + "=" * 60)
    print("Environment check complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()
