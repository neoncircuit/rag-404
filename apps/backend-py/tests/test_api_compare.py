"""Tests for answering one question with both evaluated setups."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock
from urllib.parse import quote

import pytest

from api.pipelines import FullCopy
from src.eval.run_config import CONFIGURATIONS
from src.handlers.error_handler import ModelLoadError
from src.rag.chunker import Chunk
from src.rag.vectorstore import ChromaVectorStore
from tests.api_fakes import FakeServices, make_client, parse_events

QUESTION = "What did the court decide?"


@pytest.fixture
def services() -> FakeServices:
    """Services with a matching copy."""
    fake = FakeServices()
    fake.is_compare_ready = True
    return fake


def _compare(services: FakeServices, **changes: object):
    return make_client(services).post("/api/compare", json={"question": QUESTION, "setup": "basic", **changes})


@pytest.mark.parametrize("setup", ["basic", "full"])
def test_each_setup_answers_as_it_was_measured(services: FakeServices, setup: str) -> None:
    """The settings are those of the evaluation, and there is no history."""
    reply = _compare(services, setup=setup, domain="legal")

    assert [name for name, _ in parse_events(reply.text)] == ["sources", "token", "token", "done"]
    used, unused = (services.pipeline, services.full) if setup == "basic" else (services.full, services.pipeline)
    expected = {key: value for key, value in CONFIGURATIONS[setup].items() if key != "chunk_strategy"}
    assert used.calls == [(QUESTION, {**expected, "system_prompt": "legal", "refuse_injection": None})]
    assert unused.calls == []


@pytest.mark.parametrize("wanted", [True, False])
@pytest.mark.parametrize("setup", ["basic", "full"])
def test_guard_value_reaches_both_setups(services: FakeServices, setup: str, wanted: bool) -> None:
    """It only decides whether the question is answered at all."""
    assert _compare(services, setup=setup, refuse_injection=wanted).status_code == 200
    used = services.pipeline if setup == "basic" else services.full
    assert used.calls[0][1]["refuse_injection"] is wanted


@pytest.mark.parametrize("setup", ["basic", "full"])
def test_no_answer_without_a_matching_copy(services: FakeServices, setup: str) -> None:
    """Otherwise the two answers would come from different documents."""
    services.is_compare_ready = False
    reply = _compare(services, setup=setup)
    assert (reply.status_code, reply.json()["error"]["code"]) == (409, "compare_unavailable")
    assert services.pipeline.calls == services.full.calls == []


def test_other_collection_is_refused(services: FakeServices) -> None:
    """Same rule as for a chat question."""
    client = make_client(services)
    body = {"question": QUESTION, "setup": "full"}
    reply = client.post("/api/compare", json=body, headers={"X-Collection": "work"})
    assert (reply.status_code, reply.json()["error"]["code"]) == (409, "collection_changed")


@pytest.mark.parametrize("changes", [{"setup": "best"}, {"question": " "}, {"temperature": 1}, {"history": []}])
def test_nothing_else_can_be_set(services: FakeServices, changes: dict) -> None:
    """Changed settings would no longer be the measured setup."""
    assert _compare(services, **changes).status_code == 422


def test_status_says_whether_comparing_works(services: FakeServices) -> None:
    """The page shows the view only then."""
    assert make_client(services).get("/api/status").json()["compare"] is True


def test_upload_goes_only_into_the_copy(services: FakeServices) -> None:
    """The open collection keeps its own chunks."""
    headers = {"X-Filename": quote("case.txt"), "X-Collection": "default"}
    reply = make_client(services).post("/api/compare/documents", content=b"text", headers=headers)
    assert reply.json() == {"filename": "case.txt", "chunks_created": 3, "seconds": 0.43}
    assert [name for _, name in services.full.ingest_calls] == ["case.txt"]
    assert services.pipeline.ingest_calls == []


class TestFullCopy:
    """The copy on a real store."""

    @pytest.fixture
    def store(self, tmp_path: Path) -> ChromaVectorStore:
        """Store with one document in its open collection."""
        store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"), collection_name="demo")
        self._add(store, "a")
        return store

    @staticmethod
    def _add(store: ChromaVectorStore, document_id: str, strategy: str = "sentences") -> None:
        text, metadata = "The court allowed it.", {"strategy": strategy}
        chunk = Chunk(content=text, document_id=document_id, chunk_id=document_id, chunk_index=0, metadata=metadata)
        store.add_documents([chunk], [[1.0, 0.0]])

    def _fill(self, store: ChromaVectorStore, *document_ids: str, strategy: str = "recursive") -> None:
        store.switch_collection("demo-full")
        for document_id in document_ids:
            self._add(store, document_id, strategy)
        store.switch_collection("demo")

    def test_ready_only_with_the_same_documents(self, store: ChromaVectorStore) -> None:
        """Checking creates no collection."""
        assert FullCopy.is_ready(store) is False
        assert store.list_collections() == ["demo"]
        self._fill(store)
        assert FullCopy.is_ready(store) is False
        self._fill(store, "a")
        assert FullCopy.is_ready(store) is True
        self._fill(store, "b")
        assert FullCopy.is_ready(store) is False

    def test_copy_with_other_chunks_is_not_ready(self, store: ChromaVectorStore) -> None:
        """A document added through the page has the chunks of basic."""
        self._fill(store, "a", strategy="sentences")
        assert FullCopy.is_ready(store) is False

    def test_two_empty_collections_are_not_ready(self, tmp_path: Path) -> None:
        """There is nothing to compare."""
        store = ChromaVectorStore(persist_directory=str(tmp_path / "chroma"), collection_name="demo")
        self._fill(store)
        assert FullCopy.is_ready(store) is False

    @pytest.fixture
    def copy(self, store: ChromaVectorStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FullCopy:
        """Copy next to the store, with a re-ranker that loads."""
        monkeypatch.setattr("api.pipelines.CHROMA_FOLDER", str(tmp_path / "chroma"))
        monkeypatch.setattr("src.rag.reranker.CrossEncoderReranker.ensure_loaded", lambda _self: True)
        return FullCopy()

    def test_pipeline_uses_its_own_chunks_and_collection(self, store: ChromaVectorStore, copy: FullCopy) -> None:
        """It is kept, but follows the open collection. A deleted copy can be made again."""
        pipeline = copy.pipeline(store, MagicMock(), MagicMock())
        stats = pipeline.get_pipeline_stats()
        assert stats["collection_name"] == "demo-full"
        assert pipeline._chunk_strategy == CONFIGURATIONS["full"]["chunk_strategy"] == "recursive"
        assert store.collection_name == "demo"

        store.delete_collection("demo-full")
        assert copy.pipeline(store, MagicMock(), MagicMock()) is pipeline
        assert pipeline.get_pipeline_stats()["document_count"] == 0
        store.switch_collection("work")
        assert copy.pipeline(store, MagicMock(), MagicMock()).get_pipeline_stats()["collection_name"] == "work-full"

    def test_missing_reranker_is_an_error(
        self, store: ChromaVectorStore, copy: FullCopy, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The pipeline would skip it silently, and the answer would not be the measured setup."""
        monkeypatch.setattr("src.rag.reranker.CrossEncoderReranker.ensure_loaded", lambda _self: False)
        with pytest.raises(ModelLoadError):
            copy.pipeline(store, MagicMock(), MagicMock())
