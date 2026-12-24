"""
Divides a document into sections that fit in the model's context.
"""

from __future__ import annotations

from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult

# English has about 4 bytes per token. Tables and other scripts have fewer, and Ollama cuts what does not fit.
BYTES_PER_TOKEN = 2
MAX_PART_CHARS = 2000  # InputSanitizer cuts longer chunks


def text_size(text: str) -> int:
    """
    Measure text in bytes, which follow the token count better than characters in other scripts.

    Args:
        text: Text to measure.

    Returns:
        Number of bytes in UTF-8.
    """
    return len(text.encode("utf-8"))


def split_chunks(chunks: list[Chunk], max_chars: int) -> list[RetrievalResult]:
    """
    Copy the chunks, dividing those that are too long or that layer 2 would cut.

    Args:
        chunks: Chunks in document order.
        max_chars: Largest part.

    Returns:
        Parts in the form that layer 2 expects.
    """
    size = min(max_chars, MAX_PART_CHARS)
    return [
        RetrievalResult(
            chunk=Chunk(content=chunk.content[at : at + size], metadata=chunk.metadata, document_id=chunk.document_id),
            score=0.0,
        )
        for chunk in chunks
        for at in range(0, len(chunk.content), size)
    ]


def group_texts(texts: list[str], limit: int) -> list[list[str]]:
    """
    Fill groups in order.

    Args:
        texts: Texts to divide.
        limit: Largest size of a group in bytes. A single larger text gets its own group.

    Returns:
        Groups with every text exactly once.
    """
    groups: list[list[str]] = []
    room = 0
    for text in texts:
        size = text_size(text)
        if not groups or size > room:
            groups.append([])
            room = limit
        groups[-1].append(text)
        room -= size
    return groups
