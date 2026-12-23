"""
Text chunking: split documents into overlapping passages for embedding.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field

from src.handlers.error_handler import InvalidArgumentError
from src.llm.base import LocalLLMBase
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Chunk:
    """
    A chunk of text from a document.
    """

    content: str
    metadata: dict = field(default_factory=dict)
    document_id: str = ""
    chunk_id: str = ""
    chunk_index: int = 0

    def __post_init__(self):
        if not self.chunk_id:
            self.chunk_id = hashlib.md5(
                f"{self.document_id}:{self.chunk_index}:{self.content[:100]}".encode()
            ).hexdigest()


def renumber_chunks(chunks: list[Chunk], start_index: int = 0) -> list[Chunk]:
    """
    Give chunks consecutive indexes across a whole file and fresh ids.

    Args:
        chunks: Chunks from one page or part of a file.
        start_index: Index for the first chunk.

    Returns:
        New Chunk objects numbered from start_index.
    """
    return [
        Chunk(
            content=chunk.content,
            metadata=chunk.metadata,
            document_id=chunk.document_id,
            chunk_index=start_index + offset,
        )
        for offset, chunk in enumerate(chunks)
    ]


class TextChunker:
    """
    Split text into overlapping chunks using various strategies.
    """

    def chunk_by_characters(
        self,
        text: str,
        chunk_size: int = 512,
        overlap: int = 50,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Split text by character count with overlap.

        Args:
            text: Input text.
            chunk_size: Maximum characters per chunk.
            overlap: Number of overlapping characters between chunks.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks.
        """
        if not text.strip():
            return []

        if chunk_size <= 0:
            raise InvalidArgumentError("chunk_size", "must be a positive integer")
        if overlap < 0:
            raise InvalidArgumentError("overlap", "must be a non-negative integer")
        if overlap >= chunk_size:
            raise InvalidArgumentError("overlap", "must be smaller than chunk_size to guarantee progress")

        chunks = []
        start = 0
        idx = 0

        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        content=chunk_text.strip(),
                        metadata={**(metadata or {}), "strategy": "characters"},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )
                idx += 1

            start = end - overlap
            if start >= len(text):
                break

        logger.debug(f"Character chunking: {len(chunks)} chunks from {len(text)} chars")
        return chunks

    def chunk_by_sentences(
        self,
        text: str,
        chunk_size: int = 512,
        overlap: int = 1,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Split text respecting sentence boundaries.

        Args:
            text: Input text.
            chunk_size: Target characters per chunk.
            overlap: Number of sentences to overlap between chunks.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks.
        """
        if not text.strip():
            return []

        # Split into sentences
        sentences = re.split(r"(?<=[.!?])\s+", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks = []
        current_sentences: list[str] = []
        current_length = 0
        idx = 0

        for sentence in sentences:
            if current_length + len(sentence) > chunk_size and current_sentences:
                chunk_text = " ".join(current_sentences)
                chunks.append(
                    Chunk(
                        content=chunk_text,
                        metadata={**(metadata or {}), "strategy": "sentences"},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )
                idx += 1

                # Keep overlap sentences
                current_sentences = current_sentences[-overlap:] if overlap > 0 else []
                current_length = sum(len(s) + 1 for s in current_sentences)

            current_sentences.append(sentence)
            current_length += len(sentence) + 1

        # Don't forget the last chunk
        if current_sentences:
            chunk_text = " ".join(current_sentences)
            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        content=chunk_text,
                        metadata={**(metadata or {}), "strategy": "sentences"},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )

        logger.debug(f"Sentence chunking: {len(chunks)} chunks from {len(sentences)} sentences")
        return chunks

    def chunk_by_paragraphs(
        self,
        text: str,
        max_chunk_size: int = 1024,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Split text by paragraphs, merging small ones.

        Args:
            text: Input text.
            max_chunk_size: Maximum characters per chunk.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks.
        """
        if not text.strip():
            return []

        paragraphs = re.split(r"\n\s*\n", text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        chunks = []
        current_parts: list[str] = []
        current_length = 0
        idx = 0

        for para in paragraphs:
            if current_length + len(para) > max_chunk_size and current_parts:
                chunk_text = "\n\n".join(current_parts)
                chunks.append(
                    Chunk(
                        content=chunk_text,
                        metadata={**(metadata or {}), "strategy": "paragraphs"},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )
                idx += 1
                current_parts = []
                current_length = 0

            current_parts.append(para)
            current_length += len(para) + 2

        if current_parts:
            chunk_text = "\n\n".join(current_parts)
            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        content=chunk_text,
                        metadata={**(metadata or {}), "strategy": "paragraphs"},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )

        logger.debug(f"Paragraph chunking: {len(chunks)} chunks from {len(paragraphs)} paragraphs")
        return chunks

    def chunk_by_tokens(
        self,
        text: str,
        chunk_size: int = 256,
        overlap: int = 20,
        tokenizer: LocalLLMBase | None = None,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Split text by token count using a model's tokenizer.

        Falls back to character-based estimation if no tokenizer is provided.

        Args:
            text: Input text.
            chunk_size: Maximum tokens per chunk.
            overlap: Token overlap between chunks.
            tokenizer: A model client with count_tokens() method, or None.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks.
        """
        if not text.strip():
            return []

        # Estimate chars per token
        if tokenizer:
            try:
                sample_count = tokenizer.count_tokens(text[:1000])
                chars_per_token = min(1000, len(text)) / max(1, sample_count)
            except Exception:
                chars_per_token = 4.0
        else:
            chars_per_token = 4.0

        # Convert token limits to character limits
        char_chunk_size = int(chunk_size * chars_per_token)
        char_overlap = int(overlap * chars_per_token)

        return self.chunk_by_characters(
            text,
            chunk_size=char_chunk_size,
            overlap=char_overlap,
            document_id=document_id,
            metadata={**(metadata or {}), "strategy": "tokens"},
        )

    # ─── TYPE_ALIAS for embedding client ─────────────────────────────
    # Accept any object with embed_documents() to avoid circular imports.
    _EmbeddingClient = object

    def chunk_recursive(
        self,
        text: str,
        chunk_size: int = 512,
        overlap: int = 50,
        separators: list[str] | None = None,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Split text by recursively descending through a hierarchy of separators.

        Attempts paragraph boundaries first, then sentence boundaries, then
        character boundaries as a last resort. Small adjacent segments are
        merged up to chunk_size to avoid tiny chunks.

        Args:
            text: Input text.
            chunk_size: Maximum characters per chunk.
            overlap: Number of characters to overlap between adjacent chunks.
            separators: Ordered list of separators (default: paragraphs, newlines, sentences, spaces).
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks with strategy="recursive" in metadata.
        """
        if not text.strip():
            return []

        if separators is None:
            separators = ["\n\n", "\n", ". ", " "]

        raw_splits = self._recursive_split(text, separators, chunk_size)
        merged = self._merge_small_splits(raw_splits, chunk_size)
        chunks = self._apply_overlap_and_build(merged, chunk_size, overlap, document_id, metadata, "recursive")

        logger.debug(
            f"Recursive chunking: {len(chunks)} chunks from {len(text)} chars with {len(separators)} separator levels"
        )
        return chunks

    def _recursive_split(
        self,
        text: str,
        separators: list[str],
        chunk_size: int,
    ) -> list[str]:
        """
        Recursively split text using the separator hierarchy.

        Args:
            text: Text to split.
            separators: Remaining separators to try.
            chunk_size: Maximum size for a segment before descending.

        Returns:
            List of text segments, all within chunk_size (except when no separator works).
        """
        if not text.strip():
            return []

        if len(text) <= chunk_size:
            return [text.strip()]

        if not separators:
            # No separators left — fall back to character splitting
            return [
                text[i : i + chunk_size] for i in range(0, len(text), chunk_size) if text[i : i + chunk_size].strip()
            ]

        separator = separators[0]
        remaining_separators = separators[1:]

        parts = text.split(separator)
        parts = [p for p in parts if p.strip()]

        if len(parts) == 1:
            # Separator didn't actually split anything — try next one
            return self._recursive_split(text, remaining_separators, chunk_size)

        # Recursively split any part that is still too large
        result: list[str] = []
        for part in parts:
            if len(part) > chunk_size:
                result.extend(self._recursive_split(part, remaining_separators, chunk_size))
            else:
                result.append(part.strip())

        return result

    def _merge_small_splits(
        self,
        splits: list[str],
        chunk_size: int,
    ) -> list[str]:
        """
        Merge adjacent small segments up to chunk_size.

        Args:
            splits: Raw split segments.
            chunk_size: Maximum merged segment size.

        Returns:
            List of merged segments.
        """
        if not splits:
            return []

        merged: list[str] = []
        current = splits[0]

        for segment in splits[1:]:
            # +1 for the joining space/newline
            if len(current) + 1 + len(segment) <= chunk_size:
                current = current + "\n" + segment
            else:
                merged.append(current)
                current = segment

        if current.strip():
            merged.append(current)

        return merged

    def chunk_semantic(
        self,
        text: str,
        chunk_size: int = 512,
        embedding_client: TextChunker._EmbeddingClient | None = None,
        similarity_threshold: float = 0.75,
        document_id: str = "",
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """
        Group text into chunks based on embedding similarity of sentences.

        Splits text into sentences, embeds each, then merges consecutive
        sentences whose cosine similarity exceeds similarity_threshold.
        When a merged group exceeds chunk_size, it is finalized as a chunk.

        Falls back to chunk_by_sentences if no embedding_client is provided.

        Args:
            text: Input text.
            chunk_size: Maximum characters per chunk.
            embedding_client: Embedding client with embed_documents() method.
            similarity_threshold: Minimum cosine similarity to merge sentences.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.

        Returns:
            List of Chunks with strategy="semantic" in metadata.
        """
        if not text.strip():
            return []

        if embedding_client is None:
            logger.debug("No embedding client provided — falling back to sentence chunking")
            chunks = self.chunk_by_sentences(
                text,
                chunk_size=chunk_size,
                document_id=document_id,
                metadata=metadata,
            )
            # Override strategy label to indicate fallback
            for chunk in chunks:
                chunk.metadata["strategy"] = "semantic (fallback)"
            return chunks

        # Split into sentences
        sentences = re.split(r"(?<=[.!?])\s+", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if len(sentences) <= 1:
            return [
                Chunk(
                    content=text.strip(),
                    metadata={**(metadata or {}), "strategy": "semantic"},
                    document_id=document_id,
                    chunk_index=0,
                )
            ]

        # Embed all sentences in one batch
        embeddings = embedding_client.embed_documents(sentences)

        # Group sentences by consecutive similarity
        groups: list[list[str]] = [[sentences[0]]]
        group_lengths: list[int] = [len(sentences[0])]

        for i in range(1, len(sentences)):
            similarity = self._cosine_similarity(embeddings[i - 1], embeddings[i])

            current_length = group_lengths[-1] + 1 + len(sentences[i])

            if similarity >= similarity_threshold and current_length <= chunk_size:
                groups[-1].append(sentences[i])
                group_lengths[-1] = current_length
            else:
                groups.append([sentences[i]])
                group_lengths.append(len(sentences[i]))

        # Build chunks from groups
        chunks = []
        for idx, group in enumerate(groups):
            chunk_text = " ".join(group)
            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        content=chunk_text,
                        metadata={
                            **(metadata or {}),
                            "strategy": "semantic",
                            "num_sentences": len(group),
                        },
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )

        logger.debug(
            f"Semantic chunking: {len(chunks)} chunks from {len(sentences)} sentences "
            f"(threshold={similarity_threshold})"
        )
        return chunks

    @staticmethod
    def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
        """
        Compute cosine similarity between two vectors.

        Args:
            vec_a: First vector.
            vec_b: Second vector.

        Returns:
            Cosine similarity in [-1, 1].
        """
        dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)

    def _apply_overlap_and_build(
        self,
        segments: list[str],
        chunk_size: int,
        overlap: int,
        document_id: str,
        metadata: dict | None,
        strategy: str,
    ) -> list[Chunk]:
        """
        Build Chunk objects with overlap from a list of segments.

        Args:
            segments: Pre-split text segments.
            chunk_size: Maximum characters per chunk.
            overlap: Number of trailing characters to prepend from previous chunk.
            document_id: ID of the source document.
            metadata: Additional metadata to attach.
            strategy: Strategy name for metadata.

        Returns:
            List of Chunks with overlap applied.
        """
        if not segments:
            return []

        chunks: list[Chunk] = []
        prev_tail = ""

        for idx, segment in enumerate(segments):
            content = segment
            if prev_tail and overlap > 0:
                content = prev_tail[-overlap:] + " " + content

            content = content.strip()

            if content:
                chunks.append(
                    Chunk(
                        content=content,
                        metadata={**(metadata or {}), "strategy": strategy},
                        document_id=document_id,
                        chunk_index=idx,
                    )
                )

            prev_tail = segment

        return chunks
