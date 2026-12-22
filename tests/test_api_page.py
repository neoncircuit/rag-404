"""Tests for serving the built chat page and its Content-Security-Policy."""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.backend.main import create_app
from apps.backend.page import script_hashes
from apps.backend.settings import WebSettings
from tests.api_fakes import BASE_URL, FakeServices

SCRIPTS = ["plain();", ' \n{"é": "&amp;"} ', "if (a < b && c > d) run('<b>');"]
PAGE = (
    f'<script src="/_next/app.js"></script><script>{SCRIPTS[0]}</script>'
    f'<p>text</p><script id="data" type="module">{SCRIPTS[1]}</script><script>{SCRIPTS[2]}</script>'
)


def _source(script: str) -> str:
    """Policy source of a script, worked out independently of the code under test."""
    return f"'sha256-{base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()}'"


POLICY = (
    "default-src 'self'; connect-src 'self'; script-src 'self' "
    + " ".join(_source(script) for script in SCRIPTS)
    + "; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


def _client(folder: Path) -> TestClient:
    """Client of an app that serves the page in a folder."""
    return TestClient(create_app(WebSettings(), FakeServices(), folder), base_url=BASE_URL)


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    """Client of an app with a small built page. A file next to the page must stay private."""
    folder = tmp_path / "out"
    (folder / "_next").mkdir(parents=True)
    (folder / "index.html").write_text(PAGE, encoding="utf-8")
    (folder / "_next" / "app.js").write_text("export {};", encoding="utf-8")
    (folder / "icon.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")
    return _client(folder)


def test_only_inline_scripts_are_hashed_exactly_as_written() -> None:
    """Spaces, non-ASCII text and HTML characters count, and scripts with a src do not."""
    assert script_hashes(PAGE) == [_source(script) for script in SCRIPTS]


@pytest.mark.parametrize(
    ("path", "content_type"), [("/", "text/html"), ("/_next/app.js", "javascript"), ("/icon.svg", "image/svg+xml")]
)
def test_page_files_are_served(client: TestClient, path: str, content_type: str) -> None:
    """The page, its scripts and its icon load."""
    reply = client.get(path)
    assert reply.status_code == 200
    assert content_type in reply.headers["content-type"]


def test_browser_must_check_for_a_new_page(client: TestClient) -> None:
    """A cached page would not match the hashes of a new build."""
    assert client.get("/").headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [
        ("GET", "/api/chat", 405, "invalid_request"),
        ("GET", "/api/nope", 404, "not_found"),
        ("GET", "/nope", 404, "not_found"),
        ("GET", "/../package.json", 404, "not_found"),
        ("GET", "/_next/../../package.json", 404, "not_found"),
        ("GET", "/_next/%2e%2e/%2e%2e/package.json", 404, "not_found"),
        ("GET", "/_next/..%2f..%2fpackage.json", 404, "not_found"),
    ],
)
def test_other_paths_keep_the_error_format(client: TestClient, method: str, path: str, status: int, code: str) -> None:
    """The page does not change the API's replies, and gives no access to other files."""
    reply = client.request(method, path)
    assert (reply.status_code, reply.json()["error"]["code"]) == (status, code)
    assert reply.headers["content-security-policy"] == POLICY


@pytest.mark.parametrize("path", ["/", "/_next/app.js", "/icon.svg", "/api/health"])
def test_every_reply_has_the_policy_and_checks_the_host(client: TestClient, path: str) -> None:
    """The guard covers the page as well as the API."""
    assert client.get(path).headers["content-security-policy"] == POLICY
    refused = client.get(path, headers={"host": "evil.example"})
    assert refused.status_code == 403
    assert refused.headers["content-security-policy"] == POLICY


def test_server_starts_without_a_built_page(tmp_path: Path) -> None:
    """The API works, and the page says what to run."""
    client = _client(tmp_path / "missing")
    assert client.get("/api/health").status_code == 200
    reply = client.get("/")
    assert (reply.status_code, reply.json()["error"]["code"]) == (503, "page_not_built")
    assert "pnpm build" in reply.json()["error"]["message"]
    assert "script-src 'self'; object-src 'none'" in reply.headers["content-security-policy"]
