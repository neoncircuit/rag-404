"""
One-time model download script.

Downloads recommended GGUF and embedding models for offline use.
Run with: python scripts/download_models.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import resolve_path


def download_gguf_model():
    """
    Download a recommended GGUF model from Hugging Face.

    Returns:
        True if the model was downloaded successfully, False otherwise.
    """
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("Install huggingface_hub first: pip install huggingface_hub")
        return False

    models_dir = resolve_path("models")
    models_dir.mkdir(exist_ok=True)

    print("Downloading Mistral-7B-Instruct Q4_K_M (recommended, ~4.4GB)...")
    print("This is a one-time download.\n")

    try:
        path = hf_hub_download(
            repo_id="TheBloke/Mistral-7B-Instruct-v0.2-GGUF",
            filename="mistral-7b-instruct-v0.2.Q4_K_M.gguf",
            local_dir=str(models_dir),
        )
        print(f"Downloaded to: {path}")
        return True
    except Exception as e:
        print(f"Download failed: {e}")
        print("\nAlternative: Download manually from Hugging Face and place in models/")
        return False


def download_embedding_model():
    """
    Pre-download the Sentence Transformer embedding model.

    Returns:
        True if the embedding model was downloaded successfully, False otherwise.
    """
    print("\nDownloading embedding model (all-MiniLM-L6-v2, ~80MB)...")

    try:
        from sentence_transformers import SentenceTransformer

        cache_dir = resolve_path("models/embeddings")
        cache_dir.mkdir(parents=True, exist_ok=True)

        model = SentenceTransformer("all-MiniLM-L6-v2", cache_folder=str(cache_dir))
        # Quick test
        embedding = model.encode(["test"])
        print(f"Embedding model ready (dimension: {embedding.shape[1]})")
        return True
    except Exception as e:
        print(f"Download failed: {e}")
        return False


def main():
    print("=" * 60)
    print("  RAG-404 Model Download")
    print("=" * 60)
    print()
    print("This script downloads the models needed for offline RAG.")
    print("After this, the system works with zero network connectivity.\n")

    # Check if user prefers Ollama
    print("If you use Ollama, you can skip the GGUF download:")
    print("  ollama pull mistral\n")

    choice = input("Download GGUF model? (y/N): ").strip().lower()
    if choice == "y":
        download_gguf_model()
    else:
        print("Skipping GGUF download.")

    # Always download embedding model
    download_embedding_model()

    print("\n" + "=" * 60)
    print("Setup complete! You can now run the system offline.")
    print("=" * 60)


if __name__ == "__main__":
    main()
