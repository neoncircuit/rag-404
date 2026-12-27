"""Tests for showing and correcting document types through the API."""

from __future__ import annotations

import pytest

from src.handlers.error_handler import VectorStoreError
from tests.api_fakes import FakeServices, FakeStore, make_client

DOCUMENT = {"document_id": "a1", "filename": "case.txt", "file_type": "txt", "chunk_count": 2}


def services() -> FakeServices:
    """One stored document without a type."""
    fake = FakeServices()
    fake.store = FakeStore([{**DOCUMENT, "document_type": "unknown", "document_type_by": None}])
    return fake


def test_a_type_can_be_corrected() -> None:
    """The list shows it afterwards."""
    client = make_client(services())
    reply = client.put("/api/documents/a1/type", json={"type": "judgment"}, headers={"X-Collection": "default"})
    assert (reply.status_code, reply.json()) == (200, {"document_type": "judgment", "document_type_by": "user"})
    listed = client.get("/api/documents").json()[0]
    assert (listed["document_type"], listed["document_type_by"]) == ("judgment", "user")
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize("body", [{"type": "recipe"}, {"type": ""}, {"type": 1}, {}, {"type": "study", "by": "model"}])
def test_only_a_type_from_the_list_is_accepted(body: dict) -> None:
    """A free text would end up in the store and later in a filter."""
    fake = services()
    reply = make_client(fake).put("/api/documents/a1/type", json=body)
    assert (reply.status_code, reply.json()["error"]["code"]) == (422, "invalid_request")
    assert fake.store.documents[0]["document_type"] == "unknown"


def test_a_missing_document_and_another_collection_are_refused() -> None:
    """Both can happen when a second window is open."""
    client = make_client(services())
    gone = client.put("/api/documents/zz/type", json={"type": "study"})
    assert (gone.status_code, gone.json()["error"]["code"]) == (404, "not_found")
    other = client.put("/api/documents/a1/type", json={"type": "study"}, headers={"X-Collection": "work"})
    assert (other.status_code, other.json()["error"]["code"]) == (409, "collection_changed")


def test_a_broken_store_gives_a_safe_error_and_frees_the_lock() -> None:
    """The reason may contain a path."""
    fake = services()
    fake.store.error = VectorStoreError("update", "/secret/path")
    client = make_client(fake)
    reply = client.put("/api/documents/a1/type", json={"type": "study"})
    assert reply.status_code >= 500
    assert "secret" not in reply.text
    assert client.get("/api/status").json()["busy"] is False


def test_settings_list_the_types() -> None:
    """So the page does not repeat them."""
    offered = make_client(services()).get("/api/settings").json()["document_types"]
    assert offered["suggest"] is False
    assert len(offered["options"]) == 11
    assert offered["options"][-1] == "unknown"


@pytest.mark.parametrize("chosen", [None, ["judgment"], ["study", "unknown"]])
def test_chat_passes_the_chosen_types_on(chosen: list[str] | None) -> None:
    """Left out or null means that everything is searched."""
    fake = services()
    settings = {} if chosen is None else {"document_types": chosen}
    reply = make_client(fake).post("/api/chat", json={"question": "Why?", "settings": settings})
    assert reply.status_code == 200
    assert fake.pipeline.calls[0][1]["document_types"] == chosen


@pytest.mark.parametrize("chosen", [[], ["recipe"], ["judgment", "recipe"], "judgment", [1], ["study"] * 60])
def test_chat_refuses_types_that_are_not_on_the_list(chosen: object) -> None:
    """A spelling mistake must not look like missing evidence, and an empty list is no choice."""
    fake = services()
    reply = make_client(fake).post("/api/chat", json={"question": "Why?", "settings": {"document_types": chosen}})
    assert (reply.status_code, reply.json()["error"]["code"]) == (422, "invalid_request")
    assert fake.pipeline.calls == []


def test_compare_takes_no_types() -> None:
    """It answers as it was measured."""
    body = {"question": "Why?", "setup": "basic", "document_types": ["study"]}
    assert make_client(services()).post("/api/compare", json=body).status_code == 422
