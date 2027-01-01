"""Tests for the summary, collection and model endpoints."""

from __future__ import annotations

from collections.abc import Generator

import pytest

from src.handlers.error_handler import OllamaConnectionError, SecurityValidationError, VectorStoreError
from src.rag.answer_stream import AnswerStream
from tests.api_fakes import FakeServices, make_client, parse_events

DOCUMENT = {"document_id": "d1", "filename": "case.pdf", "file_type": "pdf", "chunk_count": 3}


def summary_script(stream: AnswerStream) -> Generator[str, None, None]:
    """Two sections, then text."""
    for step in (1, 2):
        stream.set_progress("read", step, 2)
        yield ""
        yield ""
    yield "The case."
    stream.set_validation(True, ["1 of 9 parts of the document were not used in this summary."])
    stream.set_latency(5)


def with_document(script=summary_script) -> FakeServices:
    """Services with one stored document."""
    services = FakeServices(script)
    services.store.documents = [DOCUMENT]
    return services


def test_summary_sends_progress_text_and_warnings() -> None:
    """Progress is sent once per step, and empty text never."""
    services = with_document()
    reply = make_client(services).post("/api/documents/d1/summary")
    assert parse_events(reply.text) == [
        ("sources", {"sources": [], "model": "qwen2.5:7b"}),
        ("progress", {"stage": "read", "step": 1, "steps": 2}),
        ("progress", {"stage": "read", "step": 2, "steps": 2}),
        ("token", {"text": "The case."}),
        (
            "done",
            {
                "refusal": None,
                "validation": {
                    "passed": True,
                    "warnings": ["1 of 9 parts of the document were not used in this summary."],
                },
                "latency_ms": 5,
                "usage": None,
                "model": "qwen2.5:7b",
            },
        ),
    ]
    assert services.pipeline.calls == [("d1", {})]


def test_unknown_document_is_not_found_without_a_model() -> None:
    """The model is not needed to know that."""
    services = with_document()
    services.error = OllamaConnectionError("http://x", "down")
    client = make_client(services)
    assert client.post("/api/documents/nope/summary").status_code == 404
    assert client.post("/api/documents/d1/summary").status_code == 503
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (SecurityValidationError("retrieval", "all filtered"), "blocked_content"),
        (ConnectionError("Failed to connect to Ollama"), "llm_unavailable"),
        (RuntimeError("/home/me/secret"), "internal"),
    ],
)
def test_failure_during_a_summary(error: Exception, code: str) -> None:
    """It arrives as an event, and the server is free again."""

    def failing(stream: AnswerStream) -> Generator[str, None, None]:
        yield ""
        raise error

    client = make_client(with_document(failing))
    reply = client.post("/api/documents/d1/summary")
    name, data = parse_events(reply.text)[-1]
    assert (name, data["code"]) == ("error", code)
    assert "secret" not in reply.text
    assert client.get("/api/status").json()["busy"] is False


def test_changes_are_busy_during_a_summary_but_reads_work() -> None:
    """All share one lock."""
    replies: dict[str, int] = {}

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        for name, send in {
            "summary": lambda: client.post("/api/documents/d1/summary"),
            "create": lambda: client.post("/api/collections", json={"name": "new"}),
            "switch": lambda: client.put("/api/collections/current", json={"name": "work"}),
            "delete": lambda: client.delete("/api/collections/work"),
            "model": lambda: client.put("/api/models/current", json={"name": "llama3.2:3b"}),
            "collections": lambda: client.get("/api/collections"),
            "models": lambda: client.get("/api/models"),
        }.items():
            replies[name] = send().status_code
        yield "x"

    services = with_document(script)
    client = make_client(services)
    client.post("/api/documents/d1/summary")
    assert replies == {
        **dict.fromkeys(("summary", "create", "switch", "delete", "model"), 409),
        **dict.fromkeys(("collections", "models"), 200),
    }
    assert services.store.collections == ["work", "default"]


def test_collections_can_be_created_switched_and_deleted() -> None:
    """The whole life of a collection."""
    client = make_client(FakeServices())
    assert client.get("/api/collections").json() == {"current": "default", "collections": ["default", "work"]}
    reply = client.post("/api/collections", json={"name": "Case-2026.a_b"})
    assert reply.status_code == 201
    assert reply.json() == {"current": "default", "collections": ["Case-2026.a_b", "default", "work"]}
    assert client.put("/api/collections/current", json={"name": "work"}).json()["current"] == "work"
    assert client.delete("/api/collections/default").status_code == 204
    assert client.get("/api/collections").json() == {"current": "work", "collections": ["Case-2026.a_b", "work"]}


def test_refused_collection_changes() -> None:
    """None of them changes anything."""
    services = FakeServices()
    client = make_client(services)
    for reply, status, code in (
        (client.post("/api/collections", json={"name": "work"}), 409, "exists"),
        (client.put("/api/collections/current", json={"name": "wrok"}), 404, "not_found"),
        (client.delete("/api/collections/default"), 409, "in_use"),
        (client.delete("/api/collections/wrok"), 404, "not_found"),
    ):
        assert (reply.status_code, reply.json()["error"]["code"]) == (status, code)
    assert (services.store.collection_name, services.store.collections) == ("default", ["work", "default"])


@pytest.mark.parametrize("name", ["", "ab", "a" * 64, "-abc", "abc.", "a b c", "../etc", "naïve", "abc\n"])
def test_unusable_collection_names_are_refused(name: str) -> None:
    """Chroma would fail on them."""
    reply = make_client(FakeServices()).post("/api/collections", json={"name": name})
    assert (reply.status_code, reply.json()["error"]["code"]) == (422, "invalid_request")


def test_models_are_listed_and_switched() -> None:
    """An unknown name changes nothing."""
    services = FakeServices()
    client = make_client(services)
    assert client.get("/api/models").json()["current"] == "qwen2.5:7b"
    assert client.put("/api/models/current", json={"name": "llama3.2:3b"}).json() == {"current": "llama3.2:3b"}
    assert client.put("/api/models/current", json={"name": "gpt-oss:120b-cloud"}).status_code == 404
    assert services.model == "llama3.2:3b"


def test_broken_parts_give_clear_errors() -> None:
    """Never an empty list instead of a failure."""
    services = FakeServices()
    client = make_client(services)
    services.error = OllamaConnectionError("http://x", "down")
    services.store.error = VectorStoreError("list", "/home/me/secret")
    assert client.get("/api/models").status_code == 503
    assert client.put("/api/models/current", json={"name": "llama3.2:3b"}).status_code == 503
    for reply in (client.get("/api/collections"), client.delete("/api/collections/work")):
        assert reply.status_code == 500
        assert "secret" not in reply.text
    assert client.get("/api/status").json()["busy"] is False
