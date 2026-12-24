"""Turns HTTP errors of cloud judges into the project's exceptions."""

from src.handlers import JudgeBackendError, JudgeRateLimitError, JudgeUnavailableError

RATE_LIMITED = 429
# 529 is Anthropic's own code for an overloaded service
UNAVAILABLE = (503, 529)


def to_judge_error(backend: str, status: int | None, err: Exception) -> JudgeBackendError:
    """
    Pick the exception that tells whether another try makes sense.

    Args:
        backend: Name of the judge backend.
        status: HTTP status of the reply, None if there was none.
        err: Error raised by the service's own package.

    Returns:
        Exception to raise from ``err``.
    """
    if status == RATE_LIMITED:
        return JudgeRateLimitError(backend, str(err))
    if status in UNAVAILABLE:
        return JudgeUnavailableError(backend, str(err))
    return JudgeBackendError(backend, str(err))
