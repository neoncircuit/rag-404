"""
Chooses how much of a conversation goes into a prompt.
"""

from src.llm.base import LocalLLMBase

# Ollama has no tokenizer, so its counts are estimates: up to 14% too low for tables in the sample documents
ESTIMATE_MARGIN = 1.2
WRAPPING_TOKENS = 64  # What the model server puts around a prompt


def format_history(history: list[dict]) -> str:
    """
    Format a conversation for a prompt.

    Args:
        history: Conversation messages as [{"role": "user/assistant", "content": str}].

    Returns:
        One line for each message.
    """
    return "\n".join(f"{message.get('role', 'user').capitalize()}: {message.get('content', '')}" for message in history)


def fit_history(history: list[dict], prompt: str, reply_tokens: int, llm: LocalLLMBase) -> list[dict]:
    """
    Keep the newest messages that fit beside the rest of the prompt and the reply.

    Ollama cuts the start of a prompt that is too long without an error: the rules, then the sources.

    Args:
        history: Conversation messages, oldest first.
        prompt: The prompt without the conversation.
        reply_tokens: Longest reply.
        llm: Model that gets the prompt.

    Returns:
        The end of the conversation, starting with a question. Empty if nothing fits.
    """
    room = (llm.context_size - reply_tokens - WRAPPING_TOKENS) / ESTIMATE_MARGIN - llm.count_tokens(prompt)
    kept: list[dict] = []
    for message in reversed(history):
        room -= llm.count_tokens(format_history([message])) + 1
        if room < 0:
            break
        kept = [message, *kept]
    # An answer without its question misleads
    first = next((at for at, message in enumerate(kept) if message.get("role") == "user"), len(kept))
    return kept[first:] if len(kept) < len(history) else kept


def dropped_note(history: list[dict], kept: list[dict]) -> list[str]:
    """
    Tell the user that the model did not see the whole conversation.

    Args:
        history: The whole conversation.
        kept: What went into the prompt.

    Returns:
        One note, or none if everything was used.
    """
    if len(kept) == len(history):
        return []
    questions = sum(message.get("role") == "user" for message in kept)
    if not questions:
        return ["Earlier messages of this chat were not used, to leave room for the rules and sources."]
    last = "question and its answer" if questions == 1 else f"{questions} questions and their answers"
    return [f"Only your last {last} were used from this chat, to leave room for the rules and sources."]
