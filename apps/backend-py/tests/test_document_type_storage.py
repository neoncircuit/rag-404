"""Tests for storing document types, with the real vector store and pipeline and a fake model."""

from __future__ import annotations

from pathlib import Path

import pytest

import src.rag.pipeline as pipeline_module
from src.rag.document_types import DocumentTyper, correct_type
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore
from tests.test_document_types import CONFIG, FakeModel


class FakeEmbedding:
    """Gives every text the same vector."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


@pytest.fixture
def store(tmp_path: Path) -> ChromaVectorStore:
    """An empty real store."""
    return ChromaVectorStore(persist_directory=str(tmp_path / "chroma"))


@pytest.fixture
def file(tmp_path: Path) -> str:
    """A document of several passages."""
    path = tmp_path / "case.txt"
    path.write_text("The court decided the case. " * 60, encoding="utf-8")
    return str(path)


def build(monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, model: FakeModel, suggest: bool) -> RAGPipeline:
    """A pipeline with the suggestion switched on or off."""
    config = {**CONFIG, "suggest": suggest}
    monkeypatch.setattr(pipeline_module, "DocumentTyper", lambda llm: DocumentTyper(llm, config))
    return RAGPipeline(llm_client=model, embedding_client=FakeEmbedding(), vectorstore=store)


def types(store: ChromaVectorStore) -> list[tuple[str, str | None]]:
    """Type of each stored document and who chose it."""
    return [(item["document_type"], item["document_type_by"]) for item in store.list_documents()]


def test_a_suggested_type_is_stored_with_every_passage(
    monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, file: str
) -> None:
    """A filter needs it on each one."""
    build(monkeypatch, store, FakeModel("judgment"), suggest=True).ingest(file)
    chunks = store.get_index_chunks()
    assert len(chunks) > 1
    assert {chunk.metadata["document_type"] for chunk in chunks} == {"judgment"}
    assert types(store) == [("judgment", "model")]


def test_off_means_the_model_is_not_asked(monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, file: str) -> None:
    """The default, and how all documents were stored before."""
    model = FakeModel()
    build(monkeypatch, store, model, suggest=False).ingest(file)
    assert model.calls == []
    assert types(store) == [("unknown", None)]


def test_a_failing_model_does_not_stop_the_upload(
    monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, file: str
) -> None:
    """The document is worth more than its label."""
    result = build(monkeypatch, store, FakeModel(error=RuntimeError("down")), suggest=True).ingest(file)
    assert result.chunks_created > 1
    assert types(store) == [("unknown", "model")]


@pytest.mark.parametrize("suggest", [True, False])
def test_a_correction_survives_adding_the_file_again(
    monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, file: str, suggest: bool
) -> None:
    """The user is right, whatever the model says later."""
    pipeline = build(monkeypatch, store, FakeModel("judgment"), suggest)
    pipeline.ingest(file)
    document_id = store.list_documents()[0]["document_id"]
    before = store.keyword_index_version
    assert correct_type(store, document_id, "patient_record") is True
    assert store.keyword_index_version != before  # The keyword index keeps a copy of the metadata
    chunks = store.get_index_chunks()
    assert {chunk.metadata["document_type"] for chunk in chunks} == {"patient_record"}
    assert all(chunk.metadata["source"].endswith("case.txt") for chunk in chunks)
    pipeline.ingest(file)
    assert types(store) == [("patient_record", "user")]


def test_switching_the_suggestion_off_keeps_earlier_suggestions(
    monkeypatch: pytest.MonkeyPatch, store: ChromaVectorStore, file: str
) -> None:
    """The content is the same, so the type still fits."""
    build(monkeypatch, store, FakeModel("judgment"), suggest=True).ingest(file)
    build(monkeypatch, store, FakeModel("judgment"), suggest=False).ingest(file)
    assert types(store) == [("judgment", "model")]


def test_a_missing_document_cannot_be_corrected(store: ChromaVectorStore) -> None:
    """The page may show a document that is gone."""
    assert correct_type(store, "gone", "judgment") is False
