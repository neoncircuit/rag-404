"""Tests that nothing is done in another collection than the page shows."""

from __future__ import annotations

import httpx
import pytest

from tests.api_fakes import FakeServices, make_client

DOCUMENT = {"document_id": "id-1", "filename": "a.txt", "file_type": "txt", "chunk_count": 3}
REQUESTS = [
    ("POST", "/api/chat", {"json": {"question": "Why?"}}),
    ("POST", "/api/documents/id-1/summary", {}),
    ("POST", "/api/documents", {"content": b"hello", "headers": {"X-Filename": "a.txt"}}),
    ("DELETE", "/api/documents/id-1", {}),
    ("PUT", "/api/documents/id-1/type", {"json": {"type": "study"}}),
]


def send(services: FakeServices, method: str, url: str, options: dict, collection: str | None) -> httpx.Response:
    """Send a request that names a collection, or none."""
    headers = {**options.get("headers", {}), **({"X-Collection": collection} if collection else {})}
    return make_client(services).request(method, url, **{**options, "headers": headers})


def with_document() -> FakeServices:
    """Services with one stored document in the collection ``default``."""
    services = FakeServices()
    services.store.documents = [dict(DOCUMENT)]
    return services


@pytest.mark.parametrize(("method", "url", "options"), REQUESTS)
def test_another_open_collection_is_refused(method: str, url: str, options: dict, temp_paths: list[str]) -> None:
    """After a restart the API opens ``default``, while the page may still show another one."""
    services = with_document()
    reply = send(services, method, url, options, "client-b")
    assert (reply.status_code, reply.json()["error"]["code"]) == (409, "collection_changed")
    assert "client-b" not in reply.text
    assert services.pipeline.calls == services.pipeline.ingest_calls == services.store.deleted == []
    assert services.store.documents == [DOCUMENT]
    # The server is free again
    assert send(services, method, url, options, "default").status_code in (200, 204)


@pytest.mark.parametrize("collection", ["default", None])
@pytest.mark.parametrize(("method", "url", "options"), REQUESTS)
def test_the_same_or_no_name_is_accepted(
    method: str, url: str, options: dict, collection: str | None, temp_paths: list[str]
) -> None:
    """The page sends no name before the first status reply."""
    assert send(with_document(), method, url, options, collection).status_code in (200, 204)
