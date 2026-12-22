"""
Module 5 Demo: Launch the Streamlit RAG Application.

Validates the environment and launches the app.
Run with: python examples/streamlit_launcher.py
"""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import resolve_path


def find_available_port(start: int = 8501, end: int = 8510) -> int:
    """
    Find the first available port in a range.

    Scans from start to end (inclusive) and returns the first port
    that is not currently in use.

    Args:
        start: First port to try.
        end: Last port to try (inclusive).

    Returns:
        The first available port number.

    Raises:
        RuntimeError: If no port in the range is available.
    """
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("localhost", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No available port found in range {start}-{end}")


def main():
    print("=" * 60)
    print("  RAG-404 Application Launcher")
    print("=" * 60)

    # Quick environment check
    print("\nChecking environment...")

    # Check Streamlit
    try:
        import streamlit

        print(f"  Streamlit: {streamlit.__version__} [OK]")
    except ImportError:
        print("  Streamlit: not installed. Run: pip install streamlit")
        sys.exit(1)

    # Check Ollama — auto-start if not running, then list models
    import ollama

    client = ollama.Client()
    try:
        ollama_models = client.list().models or []
    except Exception:
        print("  Ollama: not running — starting...")
        env = {**os.environ, "OLLAMA_NUM_GPU": "99"}
        subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        time.sleep(3)
        try:
            ollama_models = client.list().models or []
        except Exception:
            ollama_models = []
            print("  Ollama: failed to start. Install ollama or place a .gguf in models/")

    for model in ollama_models:
        print(f"  Ollama [{model.model}]  ({(model.size or 0) / 1024**3:.1f} GB)")

    # Check GGUF models
    models_dir = resolve_path("models")
    gguf_files = list(models_dir.glob("*.gguf")) if models_dir.exists() else []
    for f in gguf_files:
        print(f"  GGUF  [{f.name}]  ({f.stat().st_size / 1024**3:.1f} GB)")

    if not ollama_models and not gguf_files:
        print("  No models found. Run: ollama pull qwen2.5:7b")
        sys.exit(1)

    print()

    # Find available port
    try:
        port = find_available_port()
    except RuntimeError as e:
        print(f"  {e}")
        sys.exit(1)

    # Launch
    app_path = Path(__file__).parent.parent / "src" / "app" / "streamlit_app.py"
    print(f"\nLaunching: {app_path}")
    print(f"The app will open in your browser at http://localhost:{port}\n")

    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(app_path),
            "--browser.gatherUsageStats=false",
            f"--server.port={port}",
        ]
    )


if __name__ == "__main__":
    main()
