"""
Formats the server-sent events of an answer.
"""

import json

from src.rag.pdf_regions import OVERVIEW
from src.rag.retriever import RetrievalResult

SNIPPET_CHARS = 500


def format_event(name: str, data: dict) -> str:
    """
    Format one server-sent event.

    Args:
        name: Event name.
        data: JSON content. Non-ASCII text is escaped, so any model output can be encoded.

    Returns:
        Text of the event.
    """
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


def base_name(name: str) -> str:
    """
    Drop the folders from a stored file name.

    Args:
        name: File name or path, from any system.

    Returns:
        Last part of the path.
    """
    return name.replace("\\", "/").rsplit("/", 1)[-1]


def describe_source(index: int, result: RetrievalResult) -> dict:
    """
    Describe one chunk without the path of its file.

    Args:
        index: Number used in the answer, starting at 1.
        result: Retrieved chunk.

    Returns:
        ``Source`` object of the contract.
    """
    metadata = result.chunk.metadata
    # The user has to see all that the model read of a text that is not in the document
    whole = metadata.get("region") == OVERVIEW
    name = str(metadata.get("filename") or metadata.get("source") or "")
    return {
        "index": index,
        "filename": base_name(name),
        "page": metadata.get("page"),
        "score": float(result.score),
        "snippet": result.chunk.content if whole else result.chunk.content[:SNIPPET_CHARS],
        "ocr_backend": metadata.get("ocr_backend"),
        "region": metadata.get("region"),
    }
