"""
Tests for the ChromaDB vector store.
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rag.chunker import Chunk
from src.rag.vectorstore import ChromaVectorStore, _chroma_settings


class TestChromaVectorStore:
    def test_telemetry_disabled_in_settings(self):
        """Chroma client settings must disable anonymous telemetry."""
        settings = _chroma_settings()
        assert settings.anonymized_telemetry is False

    @pytest.fixture
    def store(self, tmp_path):
        return ChromaVectorStore(
            persist_directory=str(tmp_path / "chroma"),
            collection_name="test",
        )

    @pytest.fixture
    def sample_chunks(self):
        return [
            Chunk(
                content="HIPAA protects patient data",
                document_id="d1",
                chunk_index=0,
                metadata={"source": "a.txt", "file_type": "txt"},
            ),
            Chunk(
                content="Encryption is required for ePHI",
                document_id="d1",
                chunk_index=1,
                metadata={"source": "a.txt", "file_type": "txt"},
            ),
            Chunk(
                content="Python is a programming language",
                document_id="d2",
                chunk_index=0,
                metadata={"source": "b.txt", "file_type": "txt"},
            ),
        ]

    @pytest.fixture
    def sample_embeddings(self):
        np.random.seed(42)
        return np.random.randn(3, 384).tolist()

    def test_add_and_query(self, store, sample_chunks, sample_embeddings):
        store.add_documents(sample_chunks, sample_embeddings)

        results = store.query(
            query_embedding=sample_embeddings[0],
            n_results=2,
        )
        assert len(results["documents"]) == 2

    def test_collection_stats(self, store, sample_chunks, sample_embeddings):
        store.add_documents(sample_chunks, sample_embeddings)
        stats = store.get_collection_stats()
        assert stats["document_count"] == 3
        assert stats["collection_name"] == "test"

    def test_list_collections(self, store):
        collections = store.list_collections()
        assert "test" in collections

    def test_create_collection(self, store):
        store.create_collection("new_collection")
        assert "new_collection" in store.list_collections()

    def test_switch_collection(self, store, sample_chunks, sample_embeddings):
        store.add_documents(sample_chunks, sample_embeddings)

        store.create_collection("other")
        store.switch_collection("other")

        stats = store.get_collection_stats()
        assert stats["collection_name"] == "other"
        assert stats["document_count"] == 0

    def test_delete_collection(self, store):
        store.create_collection("temp")
        assert "temp" in store.list_collections()

        store.delete_collection("temp")
        assert "temp" not in store.list_collections()

    def test_delete_documents(self, store, sample_chunks, sample_embeddings):
        store.add_documents(sample_chunks, sample_embeddings)
        assert store.get_collection_stats()["document_count"] == 3

        store.delete_documents([sample_chunks[0].chunk_id])
        assert store.get_collection_stats()["document_count"] == 2

    def test_add_empty(self, store):
        store.add_documents([], [])  # Should not raise

    def test_mismatch_raises(self, store, sample_chunks):
        from src.handlers.error_handler import VectorStoreError

        with pytest.raises(VectorStoreError):
            store.add_documents(sample_chunks, [[0.1, 0.2]])  # Wrong count

    def test_more_chunks_than_one_chroma_call_allows(self, store, monkeypatch):
        """A long document is stored and deleted completely."""
        monkeypatch.setattr(store._client, "get_max_batch_size", lambda: 4)
        chunks = [Chunk(content=f"Clause {i}", document_id="long", chunk_index=i) for i in range(10)]
        calls = []
        original = store._collection.upsert
        monkeypatch.setattr(store._collection, "upsert", lambda **kw: (calls.append(len(kw["ids"])), original(**kw)))
        store.add_documents(chunks, [[0.1, float(i), 0.3] for i in range(10)])
        assert calls == [4, 4, 2]
        assert store.list_documents()[0]["chunk_count"] == 10
        assert store.delete_by_document_id("long") == 10
        assert store.list_documents() == []

    def test_keyword_index_version_sees_another_program(self, store, tmp_path, sample_chunks, sample_embeddings):
        """Streamlit and the API may have the same folder open."""
        before = store.keyword_index_version
        other = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"), collection_name="test")
        other.add_documents(sample_chunks, sample_embeddings)
        assert store.keyword_index_version != before

    def test_upsert_idempotent(self, store, sample_chunks, sample_embeddings):
        store.add_documents(sample_chunks, sample_embeddings)
        store.add_documents(sample_chunks, sample_embeddings)  # Upsert same IDs
        assert store.get_collection_stats()["document_count"] == 3


def test_store_opens_from_several_threads_at_once(tmp_path):
    """
    Several Streamlit tabs open the same store at the same moment after a start.
    """
    threads = 4
    for attempt in range(5):
        folder = str(tmp_path / f"chroma-{attempt}")
        barrier = Barrier(threads)

        def open_store(_index, folder=folder, barrier=barrier):
            barrier.wait()
            return ChromaVectorStore(persist_directory=folder).get_collection_stats()["document_count"]

        with ThreadPoolExecutor(threads) as pool:
            assert list(pool.map(open_store, range(threads))) == [0] * threads
