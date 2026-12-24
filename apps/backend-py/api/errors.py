"""
Turns exceptions into the error replies of ``docs/web_api.md``.

Replies never repeat the request, a path or an exception message. Those go to the log.
"""

import traceback

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.handlers.error_handler import (
    CollectionChangedError,
    ContentSanitizationError,
    DocumentIngestionError,
    InsufficientMemoryError,
    ModelLoadError,
    OllamaConnectionError,
    SecurityValidationError,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)

BLOCKED = (SecurityValidationError, ContentSanitizationError)
# ConnectionError comes from the Ollama library when Ollama stops during an answer
LLM_UNAVAILABLE = (OllamaConnectionError, ModelLoadError, InsufficientMemoryError, ConnectionError)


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


def describe_error(error: Exception, *, upload: bool = False) -> tuple[int, str, str]:
    """
    Log an exception and choose the reply for it.

    Args:
        error: Exception raised while handling a request.
        upload: Whether a document was handled. Its messages may contain a path or name, so the log gets
            only the type of the error and the place in the code.

    Returns:
        HTTP status, contract code and safe message.
    """
    detail = type(error).__name__ if upload else error
    if isinstance(error, BLOCKED):
        logger.warning("Request blocked by a security layer: %s", detail)
        message = "This content was blocked by a security check."
        if upload:
            message += " Plain text documents are limited to 500,000 characters."
        return 422, "blocked_content", message
    if isinstance(error, CollectionChangedError):
        message = "Another collection was opened in the meantime, so this was not done. Check which one is open and try again."
        return 409, "collection_changed", message
    if isinstance(error, DocumentIngestionError):
        cause = type(error.__cause__).__name__ if error.__cause__ else "no text or damaged file"
        logger.warning("Document could not be extracted: %s", cause)
        return 422, "extraction_failed", "The document could not be read or contained no text."
    if isinstance(error, LLM_UNAVAILABLE):
        logger.warning("Language model unavailable: %s", detail)
        return (
            503,
            "llm_unavailable",
            "The local language model is not available. Check that it is running and installed.",
        )
    if upload:
        frames = "".join(traceback.format_tb(error.__traceback__))
        logger.error("Unexpected API error with a document: %s\n%s", detail, frames)
    else:
        logger.error("Unexpected API error", exc_info=error)
    return 500, "internal", "Something went wrong on the server. Details are in the log."


def error_response(error: Exception, *, upload: bool = False) -> JSONResponse:
    """
    Build the HTTP reply for an exception.

    Args:
        error: Exception raised while handling a request.
        upload: Whether a document was handled, see ``describe_error()``.

    Returns:
        JSON error reply.
    """
    status, code, message = describe_error(error, upload=upload)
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
