"""
Text of the low-confidence refusal, and how refused turns are kept out of a conversation.
"""

LOW_CONFIDENCE_REFUSAL = (
    "I don't have enough confidence in the retrieved context to answer this question. "
    "Try asking about something your documents state directly, or check that their text "
    "was extracted correctly."
)


def without_refusals(history: list[dict] | None) -> list[dict]:
    """
    Drop refused questions and their refusals. The query rewriter can turn later questions back into them.

    Args:
        history: Conversation messages as [{"role": "user/assistant", "content": str}], oldest first.

    Returns:
        New list with the other messages.
    """
    kept: list[dict] = []
    for message in history or []:
        if message.get("role") == "assistant" and message.get("content") == LOW_CONFIDENCE_REFUSAL:
            if kept and kept[-1].get("role") == "user":
                kept = kept[:-1]
        else:
            kept = [*kept, message]
    return kept
