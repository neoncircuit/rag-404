"""
Data and model paths start at the repo root, whatever the current folder is.
"""

import subprocess
import sys
from pathlib import Path

import pytest

import config
from config import resolve_path
from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import list_available_models
from src.rag.reranker import CrossEncoderReranker
from src.rag.vectorstore import ChromaVectorStore
from src.utils.cache import EmbeddingCache, ResponseCache
from src.utils.security_logger import SecurityAuditLogger

BACKEND = Path(__file__).resolve().parents[1]
LIGHT_SCRIPTS = [
    "scripts/download_models.py",
    "scripts/download_test_docs.py",
    "scripts/setup_environment.py",
    "examples/streamlit_launcher.py",
]


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    Temporary repo root, with another folder as the current one.
    """
    root, elsewhere = tmp_path / "repo", tmp_path / "elsewhere"
    root.mkdir()
    elsewhere.mkdir()
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.chdir(elsewhere)
    return root


def test_stores_and_logs_are_in_the_repo_root(root: Path) -> None:
    """
    Default locations, as the app uses them.
    """
    ChromaVectorStore()
    EmbeddingCache()
    ResponseCache()
    SecurityAuditLogger({"enabled": True}).log_ingestion_event("case.pdf", "rejected", "test")

    assert (root / "data/embeddings/chroma/chroma.sqlite3").is_file()
    assert (root / "data/cache/embedding_cache.db").is_file()
    assert (root / "data/cache/response_cache.db").is_file()
    assert (root / "data/security_audit.log").is_file()
    assert list(Path.cwd().iterdir()) == []


def test_models_are_listed_from_the_repo_root(root: Path) -> None:
    """
    A GGUF file in the root's model folder is found.
    """
    (root / "models").mkdir()
    (root / "models/tiny.gguf").write_bytes(b"GGUF")

    assert [model["name"] for model in list_available_models()] == ["tiny"]


def test_model_libraries_get_folders_in_the_repo_root(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    The folder that reaches the model library counts, because that is where it looks and downloads.
    """
    folders: list[str] = []

    class FakeModel:
        """Records the cache folder."""

        def __init__(self, _name: str, cache_folder: str, **_options: object) -> None:
            folders.append(cache_folder)

        def get_sentence_embedding_dimension(self) -> int:
            """Size of the vectors."""
            return 3

        get_embedding_dimension = get_sentence_embedding_dimension

    monkeypatch.setattr("sentence_transformers.SentenceTransformer", FakeModel)
    monkeypatch.setattr("sentence_transformers.CrossEncoder", FakeModel)

    LocalEmbeddingClient(cache_dir="models/embeddings/").load_model()
    CrossEncoderReranker({"enabled": True, "model_cache_dir": "models/reranker/"}).ensure_loaded()

    assert folders == [str(root / "models/embeddings"), str(root / "models/reranker")]


def test_absolute_path_stays_unchanged(root: Path, tmp_path: Path) -> None:
    """
    A folder outside the repo can still be configured.
    """
    assert resolve_path(tmp_path / "models") == tmp_path / "models"


@pytest.mark.parametrize("script", LIGHT_SCRIPTS)
def test_script_starts_from_any_folder(script: str, tmp_path: Path) -> None:
    """
    Scripts find the project's modules by themselves. Only their imports run here.
    """
    code = f"import runpy, sys; sys.path[0] = ''; runpy.run_path({str(BACKEND / script)!r}, run_name='imported')"
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
