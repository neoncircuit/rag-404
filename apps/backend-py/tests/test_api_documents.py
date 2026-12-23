"""Tests for adding, listing and deleting documents through the API."""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

from api.jobs import JobLock
from src.handlers.error_handler import (
    ContentSanitizationError,
    DocumentIngestionError,
    OllamaConnectionError,
    SecurityValidationError,
)
from tests.api_fakes import FakeServices, make_client

SECRET = "secret-private-file"


def test_upload_cleans_the_name_ingests_and_deletes_the_temp_file(temp_paths: list[str]) -> None:
    """The file name comes from the header and folders are dropped; nothing is stored by the API."""
    services = FakeServices()
    client = make_client(services)
    reply = client.post(
        "/api/documents",
        content=b"hello",
        headers={"X-Filename": "..%2F..%2FCase%20%C3%A9.txt"},
    )

    assert reply.status_code == 200
    assert reply.json() == {"filename": "Case é.txt", "chunks_created": 3, "seconds": 0.43}
    path, name = services.pipeline.ingest_calls[0]
    assert name == "Case é.txt"
    assert Path(path).suffix == ".txt"
    assert temp_paths == [path]
    assert not Path(path).exists()
    assert client.get("/api/status").json()["busy"] is False


def test_upload_removes_control_characters_and_shortens_long_names(temp_paths: list[str]) -> None:
    """Control characters are dropped and names are kept within 255 characters."""
    services = FakeServices()
    client = make_client(services)
    short = client.post("/api/documents", content=b"hello", headers={"X-Filename": "bad%00name%0A.txt"})
    long_name = "a" * 400 + ".pdf"
    long = client.post("/api/documents", content=b"hello", headers={"X-Filename": long_name})

    assert short.status_code == 200
    assert short.json()["filename"] == "badname.txt"
    assert long.status_code == 200
    saved = long.json()["filename"]
    assert len(saved) == 255
    assert saved.endswith(".pdf")
    assert all(not Path(path).exists() for path in temp_paths)


@pytest.mark.parametrize(
    "error",
    [
        SecurityValidationError("ingestion", f"Document exceeds maximum length {SECRET}"),
        ContentSanitizationError(f"/tmp/{SECRET}", f"cannot sanitize {SECRET}"),
    ],
)
def test_blocked_content_mentions_the_plain_text_limit(
    error: Exception, temp_paths: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Layer 1 rejections mention the 500,000-character limit and leak nothing."""
    services = FakeServices()
    services.pipeline.ingest_error = error
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post("/api/documents", content=b"hello", headers={"X-Filename": f"{SECRET}.txt"})

    assert reply.status_code == 422
    assert reply.json()["error"]["code"] == "blocked_content"
    assert "500,000" in reply.json()["error"]["message"]
    assert SECRET not in reply.text
    assert temp_paths and temp_paths[0] not in reply.text
    assert SECRET not in caplog.text
    assert temp_paths[0] not in caplog.text
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False


def test_extraction_failure_leaks_no_name_or_temp_path(temp_paths: list[str], caplog: pytest.LogCaptureFixture) -> None:
    """A loader failure becomes extraction_failed with a safe log line."""
    services = FakeServices()

    def leaky_hook(file_path: str, _name: str | None) -> None:
        services.pipeline.ingest_error = DocumentIngestionError(file_path, SECRET)

    services.pipeline.ingest_hook = leaky_hook
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post("/api/documents", content=b"hello", headers={"X-Filename": f"{SECRET}.txt"})

    assert reply.status_code == 422
    assert reply.json()["error"]["code"] == "extraction_failed"
    assert SECRET not in reply.text
    assert temp_paths and temp_paths[0] not in reply.text
    assert SECRET not in caplog.text
    assert temp_paths[0] not in caplog.text
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False


def test_unexpected_upload_error_is_logged_without_name_or_path(
    temp_paths: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """An unexpected error gives a generic 500; the log keeps only its type."""
    services = FakeServices()
    services.pipeline.ingest_error = RuntimeError(SECRET)
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post("/api/documents", content=b"hello", headers={"X-Filename": f"{SECRET}.txt"})

    assert reply.status_code == 500
    assert reply.json()["error"]["code"] == "internal"
    assert SECRET not in reply.text
    assert temp_paths and temp_paths[0] not in reply.text
    assert SECRET not in caplog.text
    assert temp_paths[0] not in caplog.text
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False


def test_zero_chunks_is_extraction_failed(temp_paths: list[str]) -> None:
    """An ingest that creates no chunks is reported as extraction_failed."""
    services = FakeServices()
    services.pipeline.ingest_result = SimpleNamespace(chunks_created=0, time_elapsed=0.01)
    client = make_client(services)
    reply = client.post("/api/documents", content=b"hello", headers={"X-Filename": "empty.pdf"})

    assert reply.status_code == 422
    assert reply.json()["error"]["code"] == "extraction_failed"
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize("action", ["list", "delete"])
def test_store_errors_on_document_routes_leak_nothing(
    action: str, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A vector store failure becomes a safe 500 without details in the log."""
    services = FakeServices()
    services.store.error = RuntimeError(f"cannot read /tmp/{SECRET}")
    monkeypatch.setattr("api.errors.logger", logging.getLogger("api-test"))
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.get("/api/documents") if action == "list" else client.delete("/api/documents/d1")

    assert reply.status_code == 500
    assert reply.json()["error"]["code"] == "internal"
    assert SECRET not in reply.text
    assert SECRET not in caplog.text
    assert client.get("/api/status").json()["busy"] is False


def test_upload_reports_llm_unavailable_without_leaks(temp_paths: list[str], caplog: pytest.LogCaptureFixture) -> None:
    """A missing model gives 503; the temp file is deleted and the lock freed."""
    services = FakeServices()
    services.error = OllamaConnectionError("http://127.0.0.1:11434", SECRET)
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post("/api/documents", content=b"hello", headers={"X-Filename": f"{SECRET}.txt"})

    assert reply.status_code == 503
    assert reply.json()["error"]["code"] == "llm_unavailable"
    assert SECRET not in reply.text
    assert temp_paths and temp_paths[0] not in reply.text
    assert SECRET not in caplog.text
    assert temp_paths[0] not in caplog.text
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False


def test_upload_preview_and_delete_are_busy_while_a_job_runs(
    monkeypatch: pytest.MonkeyPatch, temp_paths: list[str]
) -> None:
    """Every job endpoint returns 409 at once; reads still work."""
    services = FakeServices()
    services.store.documents = [{"document_id": "d1", "filename": "a.txt", "file_type": "txt", "chunk_count": 1}]
    lock = JobLock()
    assert lock.try_acquire()
    monkeypatch.setattr("api.main.JobLock", lambda: lock)
    client = make_client(services)
    try:
        replies = [
            client.post("/api/documents", content=b"x", headers={"X-Filename": f"{SECRET}.txt"}),
            client.post("/api/documents/preview", content=b"x", headers={"X-Filename": f"{SECRET}.txt"}),
            client.delete("/api/documents/d1"),
        ]
        assert [reply.status_code for reply in replies] == [409, 409, 409]
        assert all(reply.json()["error"]["code"] == "busy" for reply in replies)
        assert all(SECRET not in reply.text for reply in replies)
        assert services.pipeline.ingest_calls == []
        assert services.store.deleted == []
        assert temp_paths == []
        assert client.get("/api/documents").status_code == 200
        assert client.get("/api/status").json()["busy"] is True
    finally:
        lock.release()
    assert client.get("/api/status").json()["busy"] is False


def test_list_and_delete_work_without_the_language_model() -> None:
    """The documents endpoints never build the pipeline."""
    services = FakeServices()
    services.store.documents = [
        {"document_id": "doc-a", "filename": "a.txt", "file_type": "txt", "chunk_count": 2},
        {"document_id": "doc-b", "filename": "b.pdf", "file_type": "pdf", "chunk_count": 5},
    ]
    services.error = OllamaConnectionError("http://127.0.0.1:11434", "down")
    client = make_client(services)

    listed = client.get("/api/documents")
    assert listed.status_code == 200
    assert listed.json() == services.store.documents
    deleted = client.delete("/api/documents/doc-a")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get("/api/documents").json() == [
        {"document_id": "doc-b", "filename": "b.pdf", "file_type": "pdf", "chunk_count": 5}
    ]
    assert client.get("/api/status").json()["busy"] is False


def test_deleting_an_unknown_document_is_not_found() -> None:
    """A document id that is not in the store gets 404, not 500."""
    services = FakeServices()
    client = make_client(services)
    reply = client.delete("/api/documents/does-not-exist")

    assert reply.status_code == 404
    assert reply.json() == {"error": {"code": "not_found", "message": "Document not found."}}
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize("stored", ["/home/me/private/case.pdf", r"C:\Users\me\private\case.pdf"])
def test_list_never_sends_a_path(stored: str) -> None:
    """Documents added by a script have no separate name, only their path."""
    services = FakeServices()
    services.store.documents = [{"document_id": "a", "filename": stored, "file_type": "pdf", "chunk_count": 1}]
    assert make_client(services).get("/api/documents").json()[0]["filename"] == "case.pdf"


def test_log_says_why_the_model_is_unavailable_for_a_question(caplog: pytest.LogCaptureFixture) -> None:
    """Only document errors are shortened in the log."""
    services = FakeServices()
    services.error = OllamaConnectionError("http://ollama:11434", "connection refused")
    assert make_client(services).post("/api/chat", json={"question": "Why?"}).status_code == 503
    assert "connection refused" in caplog.text
