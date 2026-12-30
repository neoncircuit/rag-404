"""
Divides a document into sections that fit in the model's context.
"""

from __future__ import annotations

from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult

# English has about 4 bytes per token. Tables and other scripts have fewer, and Ollama cuts what does not fit.
BYTES_PER_TOKEN = 2
MAX_PART_CHARS = 2000  # InputSanitizer cuts longer chunks
START_SHARE = 0.7  # The start says more about a document than the end, which has the outcome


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


def start_and_end(texts: list[str], limit: int, start_share: float = START_SHARE) -> str:
    """
    Take the start and the end of a document.

    Args:
        texts: Parts of the document in order, after layer 2.
        limit: Largest size in bytes.
        start_share: Part of it for the start.

    Returns:
        Start and end, with a mark for what is left out.
    """
    room = int(limit * start_share)
    start = _fill(texts, room)
    end = _fill(texts[len(start) :][::-1], limit - room)[::-1]
    return "\n\n".join([*start, "[...]", *end])


def _fill(texts: list[str], room: int) -> list[str]:
    """
    Take whole texts from the front while they fit.
    """
    taken = []
    for text in texts:
        room -= text_size(text)
        if room < 0:
            break
        taken.append(text)
    return taken
