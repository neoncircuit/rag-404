"""Tests for upload checks and document preview."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from api.settings import WebSettings
from tests.api_fakes import FakeServices, make_client

UPLOADS = ["/api/documents", "/api/documents/preview"]
FILENAME_HEADER = {"X-Filename": "secret-client-name.txt"}


def test_preview_returns_first_2000_characters_without_storing(temp_paths: list[str]) -> None:
    """Preview extracts text from a temporary copy and stores nothing."""
    services = FakeServices()
    client = make_client(services)
    body = ("abc " * 600).encode()
    reply = client.post("/api/documents/preview", content=body, headers=FILENAME_HEADER)

    assert reply.status_code == 200
    assert reply.json() == {
        "filename": "secret-client-name.txt",
        "text": body.decode()[:2000],
        "characters": 2400,
        "pages": None,
        "quality": None,
    }
    assert services.store.documents == []
    assert services.pipeline.ingest_calls == []
    assert temp_paths and not Path(temp_paths[0]).exists()


def test_preview_reports_pages_and_quality_for_pdfs(temp_paths: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """PDF previews include total pages and the text quality assessment."""
    pages = [("Page one text. " * 10, 1), ("Page two text. " * 10, 2)]
    monkeypatch.setattr("src.rag.ingestion.extract_pages_from_pdf", lambda _path: (pages, 2))
    reply = make_client(FakeServices()).post(
        "/api/documents/preview", content=b"%PDF-1.4", headers={"X-Filename": "case.pdf"}
    )

    assert reply.status_code == 200
    data = reply.json()
    assert (data["filename"], data["pages"]) == ("case.pdf", 2)
    assert data["characters"] == len(pages[0][0]) + len(pages[1][0]) + 2
    assert data["quality"]["status"] == "ok"
    assert isinstance(data["quality"]["message"], str)
    assert not Path(temp_paths[0]).exists()


@pytest.mark.parametrize("endpoint", UPLOADS)
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-Filename": ""},
        {"X-Filename": "%ZZ.txt"},
        {"X-Filename": "%FF.txt"},
        {"X-Filename": "..%2F..%2F"},
        {"X-Filename": "%00%01"},
    ],
)
def test_missing_or_unusable_name_is_rejected(endpoint: str, headers: dict[str, str], temp_paths: list[str]) -> None:
    """A missing, malformed or empty name gets 422 before reading the body."""
    services = FakeServices()
    client = make_client(services)
    reply = client.post(endpoint, content=b"hello", headers=headers)

    assert reply.status_code == 422
    assert reply.json() == {"error": {"code": "invalid_request", "message": "The file name is missing or not usable."}}
    assert services.pipeline.ingest_calls == []
    assert temp_paths == []
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize("endpoint", UPLOADS)
@pytest.mark.parametrize("name", ["secret-tool.exe", "secret-notes.rtf", "secret-archive.pdf.zip"])
def test_unsupported_type_is_rejected(
    endpoint: str, name: str, temp_paths: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Only the four document types are accepted, without echoing the name."""
    services = FakeServices()
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post(endpoint, content=b"hello", headers={"X-Filename": name})

    assert reply.status_code == 415
    assert reply.json()["error"]["code"] == "unsupported_file"
    assert "secret-" not in reply.text
    assert "secret-" not in caplog.text
    assert services.pipeline.ingest_calls == []
    assert temp_paths == []
    assert client.get("/api/status").json()["busy"] is False


@pytest.mark.parametrize("endpoint", UPLOADS)
def test_too_large_upload_returns_413_and_deletes_the_temp_file(
    endpoint: str, temp_paths: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Size is counted while reading; the partial file is removed and the lock freed."""
    services = FakeServices()
    client = make_client(services, WebSettings(max_upload_mb=1))
    body = b"x" * (1024 * 1024 + 1)
    with caplog.at_level(logging.DEBUG):
        reply = client.post(endpoint, content=body, headers=FILENAME_HEADER)

    assert reply.status_code == 413
    assert reply.json() == {"error": {"code": "file_too_large", "message": "The file is larger than 1 MB."}}
    assert "secret-client-name" not in reply.text
    assert "secret-client-name" not in caplog.text
    assert services.pipeline.ingest_calls == []
    assert temp_paths and not Path(temp_paths[0]).exists()
    assert temp_paths[0] not in caplog.text
    assert client.get("/api/status").json()["busy"] is False


def test_preview_empty_text_is_extraction_failed_without_leaking_paths(
    temp_paths: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Empty files fail extraction without the name or temp path in reply or API log."""
    services = FakeServices()
    client = make_client(services)
    with caplog.at_level(logging.DEBUG):
        reply = client.post("/api/documents/preview", content=b"", headers={"X-Filename": "secret-empty.txt"})

    assert reply.status_code == 422
    assert reply.json()["error"]["code"] == "extraction_failed"
    assert "secret-empty" not in reply.text
    assert temp_paths and temp_paths[0] not in reply.text
    api_logs = "\n".join(record.getMessage() for record in caplog.records if record.name.startswith("api"))
    assert "secret-empty" not in api_logs
    assert temp_paths[0] not in api_logs
    assert not Path(temp_paths[0]).exists()
    assert client.get("/api/status").json()["busy"] is False
