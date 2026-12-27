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
