"""
Module 2 Demo: Basic Local LLM Completion.

Load a local model and generate a single completion.
Run with: python examples/basic_completion.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_model_config
from src.llm.utils import create_client
from src.utils.resource_monitor import get_system_memory


def main():
    print("=" * 60)
    print("  Basic Local LLM Completion")
    print("=" * 60)

    # Show system info
    mem = get_system_memory()
    print(f"\nSystem RAM: {mem['total_gb']}GB total, {mem['available_gb']}GB available")

    # Load config
    config = get_model_config()
    backend = config.get("backend", "ollama")
    print(f"Backend: {backend}")

    # Create client based on config
    if backend == "ollama":
        client = create_client("ollama", host=config["ollama"]["host"])
        model_name = config["ollama"]["default_model"]
    else:
        client = create_client(
            "llama_cpp",
            n_ctx=config["llama_cpp"]["n_ctx"],
            n_gpu_layers=config["llama_cpp"]["n_gpu_layers"],
        )
        model_name = config["llama_cpp"]["default_model"]

    # Load model
    print(f"\nLoading model: {model_name}")
    start = time.perf_counter()
    client.load_model(model_name)
    load_time = time.perf_counter() - start
    print(f"Model loaded in {load_time:.2f}s")

    # Generate
    prompt = "Explain in one paragraph why data privacy is important for healthcare."
    print(f"\nPrompt: {prompt}")
    print("\nGenerating...")

    start = time.perf_counter()
    response = client.generate(
        prompt,
        max_tokens=256,
        temperature=0.7,
    )
    gen_time = time.perf_counter() - start

    print(f"\nResponse:\n{response}")
    print(f"\nGeneration time: {gen_time:.2f}s")
    print(f"Approx tokens: {len(response) // 4}")
    print(f"Approx tokens/sec: {len(response) // 4 / gen_time:.1f}")


if __name__ == "__main__":
    main()
