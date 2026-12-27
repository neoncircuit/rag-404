"""
Texts of the refusals, and how refused turns are kept out of a conversation.
"""

LOW_CONFIDENCE_REFUSAL = (
    "I don't have enough confidence in the retrieved context to answer this question. "
    "Try asking about something your documents state directly, or check that their text "
    "was extracted correctly."
)
BLOCKED_QUESTION_REFUSAL = (
    "This question was not answered, because it tells the app to ignore your documents or to state "
    "a given claim. Ask what the documents say instead."
)
FILTERED_REFUSAL = f"{LOW_CONFIDENCE_REFUSAL} The search was limited to the document types you chose. Other documents were not searched."
_REFUSALS = frozenset({LOW_CONFIDENCE_REFUSAL, FILTERED_REFUSAL, BLOCKED_QUESTION_REFUSAL})


def evidence_refusal(document_types: list[str] | None) -> str:
    """
    Choose the refusal for a question without enough evidence.

    Args:
        document_types: Types the search was limited to, or None.

    Returns:
        Text for the user, which mentions a filter if there was one.
    """
    return LOW_CONFIDENCE_REFUSAL if document_types is None else FILTERED_REFUSAL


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
        if message.get("role") == "assistant" and message.get("content") in _REFUSALS:
            if kept and kept[-1].get("role") == "user":
                kept = kept[:-1]
        else:
            kept = [*kept, message]
    return kept
