"""
Shared test fixtures for the RAG-404 test suite.
"""

import logging
import shutil
import sys
import tempfile
from functools import partial
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from src.utils import logger  # Nothing here may log on import, see pytest_configure()


@pytest.fixture(scope="session", autouse=True)
def _audit_log_in_temporary_folder(tmp_path_factory):
    """
    Keep made-up security events out of the real audit log.
    """
    folder = tmp_path_factory.mktemp("audit")
    real_root = config.PROJECT_ROOT

    def redirected(path):
        target = config.resolve_path(path)
        return folder / target.relative_to(real_root) if target.is_relative_to(real_root) else target

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("src.utils.security_logger.resolve_path", redirected)
        (folder / "data").mkdir()
        yield


@pytest.fixture(autouse=True)
def _no_document_overview(request, monkeypatch):
    """
    Keep the two model calls of the overview out of tests about something else. Mark a test with
    ``shipped_overview`` to run it with the setting of model_config.yaml.
    """
    if request.node.get_closest_marker("shipped_overview"):
        return
    from src.rag import pipeline

    off = partial(pipeline.DocumentOverviews, config={"enabled": False})
    monkeypatch.setattr(pipeline, "DocumentOverviews", off)


def pytest_configure():
    """
    Send the app log to a temporary folder. Runs before the test modules, whose imports open the log file.
    """
    logger.PROJECT_ROOT = Path(tempfile.mkdtemp(prefix="rag404-test-logs-"))


def pytest_unconfigure():
    """
    Close and delete the temporary app log.
    """
    logging.shutdown()
    shutil.rmtree(logger.PROJECT_ROOT, ignore_errors=True)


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
