"""
Counts what a language model reads and writes for one answer.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelCall:
    """
    Tokens of one call. ``cut`` means that the prompt was too long and lost text.
    """

    read: int
    written: int
    write_seconds: float | None = None
    cut: bool = False


@dataclass(frozen=True)
class TokenUsage:
    """
    All calls of one answer together.

    Attributes:
        calls: How often the model was asked. A follow-up question needs a second call.
        read_tokens: Tokens of all prompts.
        written_tokens: Tokens of all replies, also of those that nobody sees.
        tokens_per_second: Speed of writing, or None if it was not measured.
        context_used: Prompt and reply of the fullest call.
        context_size: Most tokens the model can hold, or None if unknown.
        context_cut: Whether text was lost because it did not fit.
    """

    calls: int
    read_tokens: int
    written_tokens: int
    tokens_per_second: float | None
    context_used: int
    context_size: int | None
    context_cut: bool


def add_up(calls: tuple[ModelCall, ...], context_size: int | None) -> TokenUsage | None:
    """
    Add up the calls of one answer.

    Args:
        calls: Finished calls.
        context_size: Most tokens the model can hold, if known.

    Returns:
        The sum, or None without a call.
    """
    if not calls:
        return None
    used = max(call.read + call.written for call in calls)
    # A model that writes past the end forgets the start
    cut = any(call.cut for call in calls) or (context_size is not None and used > context_size)
    timed = [call for call in calls if call.write_seconds]
    seconds = sum(call.write_seconds or 0 for call in timed)
    return TokenUsage(
        calls=len(calls),
        read_tokens=sum(call.read for call in calls),
        written_tokens=sum(call.written for call in calls),
        tokens_per_second=round(sum(call.written for call in timed) / seconds, 1) if seconds else None,
        context_used=context_size if cut and context_size else used,
        context_size=context_size,
        context_cut=cut,
    )
