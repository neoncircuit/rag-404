"""
Module 2 Demo: Interactive Chat Session.

Terminal-based chat loop with a local LLM, maintaining conversation history.
Run with: python examples/chat_session.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_model_config
from src.llm.utils import create_client


def format_chat_history(history: list[dict], max_turns: int = 10) -> str:
    """
    Format recent conversation history into a prompt.

    Args:
        history: List of message dicts with 'role' and 'content' keys.
        max_turns: Maximum number of recent turns to include.

    Returns:
        Formatted string of the conversation history.
    """
    recent = history[-max_turns:]
    parts = []
    for msg in recent:
        role = msg["role"].capitalize()
        parts.append(f"{role}: {msg['content']}")
    return "\n".join(parts)


def main():
    print("=" * 60)
    print("  Local LLM Chat Session")
    print("  Type 'quit' to exit, 'clear' to reset history")
    print("=" * 60)

    # Load config and create client
    config = get_model_config()
    backend = config.get("backend", "ollama")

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

    print(f"\nLoading {model_name} ({backend})...")
    client.load_model(model_name)
    print("Ready!\n")

    history: list[dict] = []
    system_prompt = (
        "You are a helpful assistant. Answer questions clearly and concisely. "
        "If you don't know something, say so."
    )

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            print("Goodbye!")
            break
        if user_input.lower() == "clear":
            history.clear()
            print("History cleared.\n")
            continue

        history.append({"role": "user", "content": user_input})

        # Build prompt with history
        chat_context = format_chat_history(history)
        prompt = f"{system_prompt}\n\n{chat_context}\nAssistant:"

        # Stream the response
        print("Assistant: ", end="", flush=True)
        response_parts = []
        for chunk in client.generate_stream(
            prompt,
            max_tokens=512,
            temperature=0.7,
        ):
            print(chunk, end="", flush=True)
            response_parts.append(chunk)

        response = "".join(response_parts)
        print("\n")

        history.append({"role": "assistant", "content": response})


if __name__ == "__main__":
    main()
