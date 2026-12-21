"""
Turns exceptions into the error replies of ``docs/web_api.md``.

Replies never repeat the request, a path or an exception message. Those go to the log.
"""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.handlers.error_handler import (
    ContentSanitizationError,
    InsufficientMemoryError,
    ModelLoadError,
    OllamaConnectionError,
    SecurityValidationError,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

BLOCKED = (SecurityValidationError, ContentSanitizationError)
LLM_UNAVAILABLE = (OllamaConnectionError, ModelLoadError, InsufficientMemoryError)


def error_body(code: str, message: str) -> dict:
    """
    Build the JSON body of an error reply.

    Args:
        code: Code from the contract.
        message: Text safe to show on the page.

    Returns:
        Error object.
    """
    return {"error": {"code": code, "message": message}}


def describe_error(error: Exception) -> tuple[int, str, str]:
    """
    Log an exception and choose the reply for it.

    Args:
        error: Exception raised while handling a request.

    Returns:
        HTTP status, contract code and safe message.
    """
    if isinstance(error, BLOCKED):
        logger.warning("Request blocked by a security layer: %s", error)
        return 422, "blocked_content", "This content was blocked by a security check."
    if isinstance(error, LLM_UNAVAILABLE):
        logger.warning("Language model unavailable: %s", error)
        return (
            503,
            "llm_unavailable",
            "The local language model is not available. Check that it is running and installed.",
        )
    logger.error("Unexpected API error", exc_info=error)
    return 500, "internal", "Something went wrong on the server. Details are in the log."


def error_response(error: Exception) -> JSONResponse:
    """
    Build the HTTP reply for an exception.

    Args:
        error: Exception raised while handling a request.

    Returns:
        JSON error reply.
    """
    status, code, message = describe_error(error)
    return JSONResponse(error_body(code, message), status_code=status)


async def invalid_request_handler(_request: Request, _error: RequestValidationError) -> JSONResponse:
    """
    Reply to a body that failed validation, without FastAPI's copy of the input.

    Args:
        _request: Rejected request.
        _error: Validation details, which contain the input.

    Returns:
        422 reply.
    """
    return JSONResponse(error_body("invalid_request", "The request is not valid."), status_code=422)


async def http_error_handler(_request: Request, error: HTTPException) -> JSONResponse:
    """
    Reply to an unknown path or a wrong method in the contract's format.

    Args:
        _request: Rejected request.
        error: Framework error.

    Returns:
        Reply with the same status.
    """
    code = "not_found" if error.status_code == 404 else "invalid_request"
    message = "Not found." if error.status_code == 404 else "The request is not valid."
    return JSONResponse(error_body(code, message), status_code=error.status_code, headers=error.headers)
