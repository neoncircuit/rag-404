"""
Shared test fixtures for the RAG-404 test suite.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def sample_texts():
    """
    Sample texts for testing ingestion and embedding.
    """
    return [
        "The patient presented with acute symptoms requiring immediate attention.",
        "Under HIPAA regulations, protected health information must be safeguarded.",
        "The court ruled in favor of the defendant based on precedent set in 2019.",
        "Machine learning models can be quantized to reduce memory requirements.",
        "Retrieval-augmented generation combines search with language models.",
    ]


@pytest.fixture
def sample_embeddings():
    """
    Sample embedding vectors for testing.
    """
    np.random.seed(42)
    return np.random.randn(5, 384).astype(np.float32).tolist()


@pytest.fixture
def mock_llm_client():
    """
    Mock LLM client for testing without model loading.
    """
    client = MagicMock()
    client.model_loaded = True
    client.model_name = "mock-model"
    client.context_size = 4096
    client.generate.return_value = "This is a mock response."
    client.count_tokens.side_effect = lambda text: len(text) // 4
    return client


@pytest.fixture
def mock_embedding_client():
    """
    Mock embedding client for testing without model loading.
    """
    client = MagicMock()
    client.model_loaded = True
    client.model_name = "mock-embedding"

    np.random.seed(42)

    def mock_embed_docs(texts, batch_size=32):
        return np.random.randn(len(texts), 384).tolist()

    def mock_embed_query(text):
        return np.random.randn(384).tolist()

    client.embed_documents.side_effect = mock_embed_docs
    client.embed_query.side_effect = mock_embed_query
    client.get_embedding_dimension.return_value = 384
    return client


@pytest.fixture
def tmp_data_dir(tmp_path):
    """
    Create a temporary data directory structure.
    """
    for subdir in ["cache", "embeddings", "outputs", "prompts"]:
        (tmp_path / subdir).mkdir()
    return tmp_path


@pytest.fixture
def temp_paths(monkeypatch):
    """
    Record every temporary upload file the API creates.
    """
    import tempfile

    from api import uploads

    paths = []
    real = tempfile.NamedTemporaryFile

    def recording(*args, **kwargs):
        handle = real(*args, **kwargs)
        paths.append(handle.name)
        return handle

    monkeypatch.setattr(uploads, "NamedTemporaryFile", recording)
    return paths
