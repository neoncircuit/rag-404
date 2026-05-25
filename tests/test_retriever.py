"""
Tests for the retriever.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rag.retriever import Retriever, RetrievalResult
from src.rag.chunker import Chunk


class TestRetriever:
    @pytest.fixture
    def mock_vectorstore(self):
        store = MagicMock()
        store.query.return_value = {
            "documents": ["Doc 1 text", "Doc 2 text", "Doc 3 text"],
            "distances": [0.1, 0.3, 0.5],
            "metadatas": [
                {"source": "a.txt", "document_id": "d1", "chunk_id": "c1"},
                {"source": "b.txt", "document_id": "d2", "chunk_id": "c2"},
                {"source": "c.txt", "document_id": "d3", "chunk_id": "c3"},
            ],
        }
        return store

    @pytest.fixture
    def mock_embedder(self):
        embedder = MagicMock()
        np.random.seed(42)
        embedder.embed_query.return_value = np.random.randn(384).tolist()
        embedder.embed_documents.return_value = np.random.randn(3, 384).tolist()
        return embedder

    @pytest.fixture
    def retriever(self, mock_vectorstore, mock_embedder):
        return Retriever(mock_vectorstore, mock_embedder)

    def test_retrieve(self, retriever):
        results = retriever.retrieve("test query", n_results=3)
        assert len(results) == 3
        assert isinstance(results[0], RetrievalResult)
        assert results[0].chunk.content == "Doc 1 text"

    def test_retrieve_scores(self, retriever):
        results = retriever.retrieve("test query", n_results=3)
        # Closer distance = higher similarity
        assert results[0].score > results[2].score

    def test_retrieve_with_threshold(self, retriever):
        results = retriever.retrieve_with_threshold(
            "test query", min_score=0.6, max_results=10
        )
        for r in results:
            assert r.score >= 0.6

    def test_format_context(self):
        results = [
            RetrievalResult(
                chunk=Chunk(content="First chunk", metadata={"source": "a.txt"}),
                score=0.9,
            ),
            RetrievalResult(
                chunk=Chunk(content="Second chunk", metadata={"source": "b.txt"}),
                score=0.8,
            ),
        ]

        context = Retriever.format_context(results)
        assert "First chunk" in context
        assert "Second chunk" in context

    def test_format_context_numbered(self):
        results = [
            RetrievalResult(
                chunk=Chunk(content="First chunk", metadata={"source": "a.txt"}),
                score=0.9,
            ),
        ]

        context = Retriever.format_context(results, numbered=True)
        assert "[1]" in context
        assert "a.txt" in context

    def test_format_context_max_chars(self):
        results = [
            RetrievalResult(
                chunk=Chunk(content="A" * 500, metadata={}), score=0.9
            ),
            RetrievalResult(
                chunk=Chunk(content="B" * 500, metadata={}), score=0.8
            ),
        ]

        context = Retriever.format_context(results, max_chars=600)
        assert len(context) <= 700  # Some overhead for formatting

    def test_cosine_similarity(self):
        a = [1.0, 0.0, 0.0]
        b = [1.0, 0.0, 0.0]
        assert Retriever._cosine_similarity(a, b) == pytest.approx(1.0)

        c = [0.0, 1.0, 0.0]
        assert Retriever._cosine_similarity(a, c) == pytest.approx(0.0)

    def test_cosine_similarity_zero_vector(self):
        a = [0.0, 0.0, 0.0]
        b = [1.0, 0.0, 0.0]
        assert Retriever._cosine_similarity(a, b) == 0.0
