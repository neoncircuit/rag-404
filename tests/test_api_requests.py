"""Tests for request checks, limits and the small endpoints."""

from __future__ import annotations

import pytest

from apps.backend.main import create_app
from apps.backend.settings import WebSettings
from tests.api_fakes import BASE_URL, FakeServices, make_client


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


def test_dev_origin_is_added_to_the_apps_own() -> None:
    """The dev server's origin does not replace the normal one."""
    origins = WebSettings(dev_origin="http://localhost:3000").origins
    assert origins == {"http://localhost:3000", "http://localhost:8404", "http://127.0.0.1:8404"}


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
    assert settings["limits"] == {"question_chars": 1000, "history_items": 20, "history_item_chars": 20_000}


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
