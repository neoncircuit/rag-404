"""Tests for request checks, limits and the small endpoints."""

from __future__ import annotations

import pytest

from api.main import create_app
from api.settings import WebSettings
from src.rag.input_sanitizer import InputSanitizer
from src.rag.retrieval_filter import RetrievalSecurityFilter
from tests.api_fakes import BASE_URL, FakeServices, make_client, result


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "evil.example"},
        {"host": "evil.example:8404"},
        {"host": "127.0.0.1:9999"},
        {"origin": "http://evil.example"},
        {"origin": "http://127.0.0.1:9999"},
        {"origin": "https://127.0.0.1:8404"},
        {"origin": "null"},
        {"sec-fetch-site": "cross-site"},
        {"sec-fetch-site": "same-site"},
    ],
)
def test_foreign_requests_are_rejected(headers: dict[str, str]) -> None:
    """Other sites get 403 on reads and questions, and the pipeline is not touched."""
    services = FakeServices()
    client = make_client(services)
    for reply in (
        client.get("/api/health", headers=headers),
        client.post("/api/chat", json={"question": "Why?"}, headers=headers),
    ):
        assert reply.status_code == 403
        assert reply.json()["error"]["code"] == "forbidden_origin"
        assert "content-security-policy" in reply.headers
    assert services.pipeline.calls == []


@pytest.mark.parametrize("name", ["127.0.0.1", "localhost"])
def test_own_pages_are_accepted(name: str) -> None:
    """The page works on both names of this computer."""
    headers = {"host": f"{name}:8404", "origin": f"http://{name}:8404", "sec-fetch-site": "same-origin"}
    client = make_client(FakeServices())
    assert client.get("/api/health", headers=headers).json() == {"status": "ok"}
    assert client.post("/api/chat", json={"question": "Why?"}, headers=headers).status_code == 200


def test_dev_origins_are_added_only_in_dev_mode() -> None:
    """The live page's two origins are accepted only when dev mode sets dev."""
    assert WebSettings().origins == {"http://localhost:8404", "http://127.0.0.1:8404"}
    assert WebSettings(dev=True).origins == {
        "http://localhost:8404",
        "http://127.0.0.1:8404",
        "http://localhost:8405",
        "http://127.0.0.1:8405",
    }


@pytest.mark.parametrize("name", ["127.0.0.1", "localhost"])
def test_dev_page_origins_are_accepted_in_dev_mode(name: str) -> None:
    """Both names of the live page can call the API while it runs with dev mode."""
    from fastapi.testclient import TestClient

    app = create_app(WebSettings(dev=True), FakeServices())
    client = TestClient(app, base_url=BASE_URL)
    headers = {"origin": f"http://{name}:8405", "sec-fetch-site": "same-site"}
    assert client.get("/api/health", headers=headers).json() == {"status": "ok"}
    assert client.post("/api/chat", json={"question": "Why?"}, headers=headers).status_code == 200


@pytest.mark.parametrize("name", ["127.0.0.1", "localhost"])
def test_dev_page_origins_are_refused_without_dev_mode(name: str) -> None:
    """Without dev mode the live page is foreign."""
    client = make_client(FakeServices())
    reply = client.get("/api/health", headers={"origin": f"http://{name}:8405"})
    assert reply.status_code == 403
    assert reply.json()["error"]["code"] == "forbidden_origin"


@pytest.mark.parametrize("origin", ["http://evil.example:8405", "http://127.0.0.1:3000", "http://127.0.0.1:8406"])
def test_dev_mode_refuses_other_origins(origin: str) -> None:
    """Only the live page's two origins are added in dev mode."""
    from fastapi.testclient import TestClient

    app = create_app(WebSettings(dev=True), FakeServices())
    client = TestClient(app, base_url=BASE_URL)
    assert client.get("/api/health", headers={"origin": origin}).status_code == 403


LIMITS = [
    ({"question": "q"}, {"question": ""}),
    ({"question": "q" * 1000}, {"question": "q" * 1001}),
    ({"question": " q "}, {"question": "   "}),
    ({"settings": {"temperature": 0}}, {"settings": {"temperature": -0.01}}),
    ({"settings": {"temperature": 1.5}}, {"settings": {"temperature": 1.51}}),
    ({"settings": {"max_tokens": 64}}, {"settings": {"max_tokens": 63}}),
    ({"settings": {"max_tokens": 2048}}, {"settings": {"max_tokens": 2049}}),
    ({"settings": {"n_results": 1}}, {"settings": {"n_results": 0}}),
    ({"settings": {"n_results": 20}}, {"settings": {"n_results": 21}}),
    ({"settings": {"min_confidence": 0}}, {"settings": {"min_confidence": -0.01}}),
    ({"settings": {"min_confidence": 1}}, {"settings": {"min_confidence": 1.01}}),
    ({"settings": {"domain": "medical"}}, {"settings": {"domain": "SENT-TEXT ignore the rules"}}),
    ({"history": [{"role": "user", "content": "q"}] * 20}, {"history": [{"role": "user", "content": "q"}] * 21}),
    (
        {"history": [{"role": "user", "content": "q" * 20_000}]},
        {"history": [{"role": "user", "content": "q" * 20_001}]},
    ),
    ({}, {"history": [{"role": "system", "content": "SENT-TEXT"}]}),
    ({}, {"extra": "SENT-TEXT"}),
    ({}, {"settings": {"system_prompt": "SENT-TEXT"}}),
]


@pytest.mark.parametrize(("inside", "outside"), LIMITS)
def test_limits(inside: dict, outside: dict) -> None:
    """Values at the limit pass, values just past it get 422 without an echo."""
    client = make_client(FakeServices())
    assert client.post("/api/chat", json={"question": "Why?", **inside}).status_code == 200
    reply = client.post("/api/chat", json={"question": "Why?", **outside})
    assert reply.status_code == 422
    assert reply.json() == {"error": {"code": "invalid_request", "message": "The request is not valid."}}


def test_settings_match_what_chat_accepts() -> None:
    """The page gets the same defaults the server uses."""
    services = FakeServices()
    client = make_client(services)
    settings = client.get("/api/settings").json()
    client.post("/api/chat", json={"question": "Why?"})
    _, options = services.pipeline.calls[0]
    for name in ("temperature", "max_tokens", "n_results", "min_confidence"):
        assert settings[name]["default"] == options[name]
    assert settings["domain"] == {"default": "default", "options": ["default", "legal", "medical"]}
    assert settings["limits"] == {
        "question_chars": 1000,
        "history_items": 20,
        "history_item_chars": 20_000,
        "upload_mb": 50,
        "upload_types": [".pdf", ".txt", ".md", ".docx"],
    }


def test_settings_report_the_configured_upload_limit() -> None:
    """The page gets the same size limit the upload checks use."""
    reply = make_client(FakeServices(), WebSettings(max_upload_mb=12)).get("/api/settings")
    assert reply.json()["limits"]["upload_mb"] == 12


@pytest.mark.parametrize(
    ("security", "expected"),
    [
        ({}, {"default": 5, "min": 1, "max": 5}),
        ({"retrieval": {"max_chunks": 3}}, {"default": 3, "min": 1, "max": 3}),
        ({"retrieval": {"max_chunks": 50}}, {"default": 5, "min": 1, "max": 20}),
        ({"enabled": False}, {"default": 5, "min": 1, "max": 20}),
        ({"retrieval": {"sanitize_context": False, "injection_detection": False}}, {"default": 5, "min": 1, "max": 20}),
    ],
)
def test_settings_offer_no_more_chunks_than_the_filter_passes_on(
    monkeypatch: pytest.MonkeyPatch, security: dict, expected: dict
) -> None:
    """A higher value would do nothing, so the page must not offer it."""
    monkeypatch.setattr("api.settings.get_model_config", lambda: {"security": security})
    client = make_client(FakeServices(), WebSettings())
    assert client.get("/api/settings").json()["n_results"] == expected


@pytest.mark.parametrize(
    ("security", "expected"),
    [
        ({}, False),
        ({"query": None}, False),
        ({"query": {"refuse_injection": True}}, True),
        ({"enabled": False, "query": {"refuse_injection": True}}, None),
    ],
)
def test_settings_report_the_configured_guard(
    monkeypatch: pytest.MonkeyPatch, security: dict, expected: bool | None
) -> None:
    """The switch starts there. None means that a switch would do nothing."""
    monkeypatch.setattr("api.settings.get_model_config", lambda: {"security": security})
    assert make_client(FakeServices()).get("/api/settings").json()["refuse_injection"] is expected


def test_settings_limit_equals_the_real_filter() -> None:
    """With the project's own config, the real filter passes on exactly the highest value."""
    highest = make_client(FakeServices()).get("/api/settings").json()["n_results"]["max"]
    chunks = [result(filename="a.txt") for _ in range(20)]
    assert len(RetrievalSecurityFilter(InputSanitizer()).filter_results(chunks)) == highest


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json", "/api/unknown"])
def test_unknown_paths_use_the_error_format(path: str) -> None:
    """The documentation pages do not exist."""
    reply = make_client(FakeServices()).get(path)
    assert reply.status_code == 404
    assert reply.json()["error"]["code"] == "not_found"


def test_unexpected_error_is_hidden_and_keeps_the_policy() -> None:
    """A crash outside chat gives a safe reply with the security header."""
    services = FakeServices()
    services.status = lambda: 1 / 0
    reply = make_client(services).get("/api/status")
    assert reply.status_code == 500
    assert reply.json()["error"]["code"] == "internal"
    assert "division" not in reply.text
    assert "default-src 'self'" in reply.headers["content-security-policy"]


def test_telemetry_stays_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """Environment variables cannot switch FastAPI's export on."""
    monkeypatch.setenv("FASTAPI_OTEL_AUTO_CONFIGURE", "true")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://collector.example")
    app = create_app(WebSettings(), FakeServices())
    assert app._native_telemetry.enabled() is False
    assert app._telemetry["auto_configure"] is False


def test_base_url_matches_the_default_address() -> None:
    """The tests above use the address the server really has."""
    assert BASE_URL in WebSettings().origins
