"""
Token counting utilities for context window management.
"""

from __future__ import annotations

from src.llm.base import LocalLLMBase
from src.utils.logger import get_logger

logger = get_logger(__name__)


def estimate_tokens(text: str) -> int:
    """
    Fast heuristic token estimate when no model tokenizer is available.

    Based on the common approximation of ~4 characters per token for English text.

    Args:
        text: Input text.

    Returns:
        Estimated token count.
    """
    return max(1, len(text) // 4)


def count_tokens_for_model(text: str, model_client: LocalLLMBase) -> int:
    """
    Count tokens using a loaded model's tokenizer.

    Falls back to heuristic if the model doesn't support tokenization.

    Args:
        text: Input text.
        model_client: A loaded LocalLLMBase instance.

    Returns:
        Token count.
    """
    try:
        return model_client.count_tokens(text)
    except Exception:
        return estimate_tokens(text)


def truncate_to_token_limit(
    text: str,
    max_tokens: int,
    model_client: LocalLLMBase | None = None,
) -> str:
    """
    Truncate text to fit within a token limit.

    Uses binary search to find the right cutoff point efficiently.

    Args:
        text: Input text.
        max_tokens: Maximum allowed tokens.
        model_client: Optional model client for exact counting.

    Returns:
        Truncated text that fits within the token limit.
    """

    def count_fn(t: str) -> int:
        if model_client:
            return count_tokens_for_model(t, model_client)
        return estimate_tokens(t)

    if count_fn(text) <= max_tokens:
        return text

    # Binary search for the right length
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if count_fn(text[:mid]) <= max_tokens:
            low = mid
        else:
            high = mid - 1

    truncated = text[:low]

    # Try to cut at a sentence or word boundary
    for sep in [". ", "\n", " "]:
        last_sep = truncated.rfind(sep)
        if last_sep > len(truncated) * 0.8:
            truncated = truncated[: last_sep + len(sep)]
            break

    return truncated
