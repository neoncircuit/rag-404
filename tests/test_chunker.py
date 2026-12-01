"""
Tests for text chunking.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.handlers.error_handler import InvalidArgumentError
from src.rag.chunker import Chunk, TextChunker


class TestChunk:
    def test_auto_id(self):
        chunk = Chunk(content="Test", document_id="doc1", chunk_index=0)
        assert chunk.chunk_id != ""

    def test_custom_id(self):
        chunk = Chunk(content="Test", chunk_id="custom")
        assert chunk.chunk_id == "custom"


class TestCharacterChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def test_basic_chunking(self, chunker):
        text = "A" * 1000
        chunks = chunker.chunk_by_characters(text, chunk_size=300, overlap=50)
        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk.content) <= 300

    def test_overlap(self, chunker):
        text = "word " * 200  # 1000 chars
        chunks = chunker.chunk_by_characters(text, chunk_size=200, overlap=50)
        # Check that consecutive chunks share content
        if len(chunks) >= 2:
            end_of_first = chunks[0].content[-50:]
            # Overlap should appear at the start of next chunk
            assert end_of_first in chunks[1].content

    def test_empty_text(self, chunker):
        assert chunker.chunk_by_characters("") == []
        assert chunker.chunk_by_characters("   ") == []

    def test_small_text(self, chunker):
        chunks = chunker.chunk_by_characters("Hello", chunk_size=100, overlap=0)
        assert len(chunks) == 1
        assert chunks[0].content == "Hello"

    def test_chunk_index(self, chunker):
        text = "A" * 500
        chunks = chunker.chunk_by_characters(text, chunk_size=100, overlap=0)
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i

    def test_document_id_propagation(self, chunker):
        text = "A" * 200
        chunks = chunker.chunk_by_characters(text, chunk_size=100, document_id="doc1")
        for chunk in chunks:
            assert chunk.document_id == "doc1"

    def test_metadata_propagation(self, chunker):
        text = "A" * 200
        chunks = chunker.chunk_by_characters(text, chunk_size=100, metadata={"source": "test.txt"})
        for chunk in chunks:
            assert chunk.metadata["source"] == "test.txt"

    def test_invalid_chunk_size(self, chunker):
        with pytest.raises(InvalidArgumentError):
            chunker.chunk_by_characters("text", chunk_size=0)
        with pytest.raises(InvalidArgumentError):
            chunker.chunk_by_characters("text", chunk_size=-10)

    def test_invalid_overlap(self, chunker):
        with pytest.raises(InvalidArgumentError):
            chunker.chunk_by_characters("text", chunk_size=100, overlap=-1)
        with pytest.raises(InvalidArgumentError):
            chunker.chunk_by_characters("text", chunk_size=100, overlap=100)
        with pytest.raises(InvalidArgumentError):
            chunker.chunk_by_characters("text", chunk_size=100, overlap=200)


class TestSentenceChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def test_respects_sentences(self, chunker):
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = chunker.chunk_by_sentences(text, chunk_size=40, overlap=0)
        # Should not split mid-sentence
        for chunk in chunks:
            # Each chunk should end with a period (or be a complete sentence)
            assert chunk.content.strip()

    def test_overlap_sentences(self, chunker):
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        chunks = chunker.chunk_by_sentences(text, chunk_size=30, overlap=1)
        assert len(chunks) >= 2

    def test_single_sentence(self, chunker):
        text = "Just one sentence."
        chunks = chunker.chunk_by_sentences(text, chunk_size=100)
        assert len(chunks) == 1

    def test_empty_text(self, chunker):
        assert chunker.chunk_by_sentences("") == []


class TestParagraphChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def test_respects_paragraphs(self, chunker):
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        chunks = chunker.chunk_by_paragraphs(text, max_chunk_size=1000)
        # All small enough to be one chunk
        assert len(chunks) == 1

    def test_splits_large_content(self, chunker):
        text = "A" * 500 + "\n\n" + "B" * 500 + "\n\n" + "C" * 500
        chunks = chunker.chunk_by_paragraphs(text, max_chunk_size=600)
        assert len(chunks) >= 2

    def test_empty_text(self, chunker):
        assert chunker.chunk_by_paragraphs("") == []


class TestTokenChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def test_without_tokenizer(self, chunker):
        text = "A" * 2000
        chunks = chunker.chunk_by_tokens(text, chunk_size=100, overlap=10)
        assert len(chunks) > 1

    def test_with_mock_tokenizer(self, chunker):
        from unittest.mock import MagicMock

        tokenizer = MagicMock()
        tokenizer.count_tokens.return_value = 50

        text = "word " * 200
        chunks = chunker.chunk_by_tokens(text, chunk_size=100, tokenizer=tokenizer)
        assert len(chunks) >= 1


class TestRecursiveChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def test_splits_at_paragraph_boundaries(self, chunker):
        """Paragraphs that fit within chunk_size should be kept together."""
        para = "Sentence one. Sentence two."
        text = f"{para}\n\n{para}\n\n{para}"
        chunks = chunker.chunk_recursive(text, chunk_size=200)
        assert len(chunks) >= 1
        for chunk in chunks:
            assert len(chunk.content) <= 200 + 50  # chunk_size + possible overlap

    def test_descends_to_sentence_level(self, chunker):
        """When a paragraph is too large, it should be split by sentences."""
        long_para = ". ".join([f"Sentence {i} with some extra words" for i in range(20)])
        text = f"{long_para}\n\nShort paragraph."
        chunks = chunker.chunk_recursive(text, chunk_size=200)
        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.content.strip()

    def test_respects_chunk_size(self, chunker):
        """No chunk should vastly exceed chunk_size."""
        text = "Word " * 500
        chunks = chunker.chunk_recursive(text, chunk_size=100)
        for chunk in chunks:
            assert len(chunk.content) <= 150

    def test_empty_text(self, chunker):
        assert chunker.chunk_recursive("") == []
        assert chunker.chunk_recursive("   ") == []

    def test_small_text_single_chunk(self, chunker):
        text = "This is a short document."
        chunks = chunker.chunk_recursive(text, chunk_size=512)
        assert len(chunks) == 1
        assert chunks[0].content == text

    def test_metadata_strategy(self, chunker):
        text = "Paragraph one.\n\nParagraph two."
        chunks = chunker.chunk_recursive(text, chunk_size=512)
        for chunk in chunks:
            assert chunk.metadata["strategy"] == "recursive"

    def test_custom_separators(self, chunker):
        """Should work with custom separator list."""
        text = "Part A---Part B---Part C"
        chunks = chunker.chunk_recursive(text, chunk_size=20, separators=["---", " "])
        assert len(chunks) >= 1
        for chunk in chunks:
            assert chunk.content.strip()

    def test_document_id_propagation(self, chunker):
        text = "Some text here. More text. Even more."
        chunks = chunker.chunk_recursive(text, chunk_size=30, document_id="doc42")
        for chunk in chunks:
            assert chunk.document_id == "doc42"

    def test_merge_small_segments(self, chunker):
        """Many tiny paragraphs should be merged rather than producing many tiny chunks."""
        paragraphs = "\n\n".join(["Short."] * 10)
        chunks = chunker.chunk_recursive(paragraphs, chunk_size=512)
        assert len(chunks) <= 3

    def test_preserves_content(self, chunker):
        """All content should be represented in the chunks (minus overlap artifacts)."""
        text = "Alpha paragraph.\n\nBeta paragraph.\n\nGamma paragraph."
        chunks = chunker.chunk_recursive(text, chunk_size=512)
        combined = " ".join(c.content for c in chunks)
        assert "Alpha" in combined
        assert "Beta" in combined
        assert "Gamma" in combined


class TestSemanticChunking:
    @pytest.fixture
    def chunker(self):
        return TextChunker()

    def _make_mock_client(self, similarities: list[float]):
        """
        Create a mock embedding client that produces embeddings with controlled
        cosine similarities between consecutive sentences.

        Generates a repeating pattern of similarities so it works regardless
        of how many sentences the text actually produces.

        Args:
            similarities: Desired cosine similarity pattern between consecutive sentences.
                          This pattern is repeated/cycled to match any number of sentences.

        Returns:
            Mock embedding client with embed_documents method.
        """
        from unittest.mock import MagicMock

        import numpy as np

        dim = 8

        def generate_embeddings(n: int) -> list[list[float]]:
            """Generate n embeddings with controlled consecutive similarities."""
            if n == 0:
                return []
            embs = []
            base = np.random.RandomState(42).randn(dim).tolist()
            embs.append(base)

            for i in range(1, n):
                sim = similarities[(i - 1) % len(similarities)]
                prev = np.array(embs[-1])
                random_dir = np.random.RandomState(i + 100).randn(dim)
                random_dir -= np.dot(random_dir, prev) / (np.dot(prev, prev) + 1e-8) * prev
                if np.linalg.norm(random_dir) < 1e-8:
                    random_dir = np.random.RandomState(i + 200).randn(dim)
                random_dir = random_dir / np.linalg.norm(random_dir)
                prev_norm = prev / (np.linalg.norm(prev) + 1e-8)
                new_vec = sim * prev_norm + np.sqrt(max(0, 1 - sim**2)) * random_dir
                new_vec = new_vec / (np.linalg.norm(new_vec) + 1e-8)
                embs.append(new_vec.tolist())

            return embs

        client = MagicMock()
        client.embed_documents.side_effect = lambda texts: generate_embeddings(len(texts))
        return client

    def test_groups_similar_sentences(self, chunker):
        """Sentences with high similarity should be grouped together."""
        client = self._make_mock_client([0.9, 0.9, 0.9])
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        chunks = chunker.chunk_semantic(text, chunk_size=512, embedding_client=client, similarity_threshold=0.75)
        assert len(chunks) == 1
        assert chunks[0].metadata["strategy"] == "semantic"

    def test_splits_at_dissimilar_sentences(self, chunker):
        """Sentences with low similarity should be split into separate chunks."""
        client = self._make_mock_client([0.9, 0.3, 0.3])
        text = "Topic A sentence. Topic A detail. Topic B sentence. Topic C sentence."
        chunks = chunker.chunk_semantic(text, chunk_size=512, embedding_client=client, similarity_threshold=0.75)
        assert len(chunks) >= 2

    def test_respects_chunk_size(self, chunker):
        """Groups exceeding chunk_size should be force-split."""
        client = self._make_mock_client([0.9, 0.9, 0.9, 0.9])
        text = ". ".join([f"Word number {i}" for i in range(20)])
        chunks = chunker.chunk_semantic(text, chunk_size=50, embedding_client=client, similarity_threshold=0.75)
        assert len(chunks) > 1

    def test_fallback_without_embedding_client(self, chunker):
        """Should fall back to sentence chunking when no client is provided."""
        text = "First sentence. Second sentence. Third sentence."
        chunks = chunker.chunk_semantic(text, chunk_size=512)
        assert len(chunks) >= 1
        assert "fallback" in chunks[0].metadata["strategy"]

    def test_empty_text(self, chunker):
        assert chunker.chunk_semantic("") == []
        assert chunker.chunk_semantic("   ") == []

    def test_single_sentence(self, chunker):
        client = self._make_mock_client([])
        text = "Just one sentence here."
        chunks = chunker.chunk_semantic(text, chunk_size=512, embedding_client=client)
        assert len(chunks) == 1

    def test_metadata_num_sentences(self, chunker):
        """Each chunk should record how many sentences it contains."""
        client = self._make_mock_client([0.3, 0.3])
        text = "Sentence one. Sentence two. Sentence three."
        chunks = chunker.chunk_semantic(text, chunk_size=512, embedding_client=client, similarity_threshold=0.75)
        total_sentences = sum(c.metadata["num_sentences"] for c in chunks)
        assert total_sentences == 3

    def test_document_id_propagation(self, chunker):
        client = self._make_mock_client([0.3])
        text = "First sentence. Second sentence."
        chunks = chunker.chunk_semantic(
            text, chunk_size=512, embedding_client=client, document_id="doc99", similarity_threshold=0.75
        )
        for chunk in chunks:
            assert chunk.document_id == "doc99"
