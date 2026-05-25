"""
Tests for the embedding client (mock-based).
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.llm.embedding_client import LocalEmbeddingClient
from src.handlers.error_handler import EmbeddingError


class TestLocalEmbeddingClient:
    def test_initial_state(self):
        client = LocalEmbeddingClient(model_name="test-model")
        assert not client.model_loaded
        assert client.model_name == "test-model"

    @patch("sentence_transformers.SentenceTransformer")
    def test_load_model(self, mock_st_cls):
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_st_cls.return_value = mock_model

        client = LocalEmbeddingClient()
        client.load_model()

        assert client.model_loaded
        assert client.get_embedding_dimension() == 384
        mock_st_cls.assert_called_once()

    @patch("sentence_transformers.SentenceTransformer")
    def test_embed_documents(self, mock_st_cls):
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.encode.return_value = np.random.randn(3, 384)
        mock_st_cls.return_value = mock_model

        client = LocalEmbeddingClient()
        client.load_model()

        texts = ["Hello", "World", "Test"]
        result = client.embed_documents(texts)

        assert len(result) == 3
        assert len(result[0]) == 384

    @patch("sentence_transformers.SentenceTransformer")
    def test_embed_query(self, mock_st_cls):
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.encode.return_value = np.random.randn(1, 384)
        mock_st_cls.return_value = mock_model

        client = LocalEmbeddingClient()
        client.load_model()

        result = client.embed_query("test query")
        assert len(result) == 384

    @patch("sentence_transformers.SentenceTransformer")
    def test_embed_empty_list(self, mock_st_cls):
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_st_cls.return_value = mock_model

        client = LocalEmbeddingClient()
        client.load_model()

        result = client.embed_documents([])
        assert result == []

    @patch("sentence_transformers.SentenceTransformer")
    def test_get_embedding_dimension(self, mock_st_cls):
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_st_cls.return_value = mock_model

        client = LocalEmbeddingClient()
        client.load_model()

        assert client.get_embedding_dimension() == 384

    def test_auto_load_on_embed(self):
        """
        Client should attempt to load model automatically if not loaded.
        """
        client = LocalEmbeddingClient(model_name="nonexistent-model-xyz")
        # This will try to auto-load and fail, which is expected
        with pytest.raises(EmbeddingError):
            client.embed_query("test")
