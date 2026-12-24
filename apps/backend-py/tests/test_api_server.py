"""Tests on a real local server: disconnects, the busy reply and start-up."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Callable, Generator

import httpx
import pytest
import uvicorn

from api.main import create_app
from api.settings import WebSettings
from src.rag.answer_stream import AnswerStream
from tests.api_fakes import FakeServices, good_answer, parse_events

WAIT_SECONDS = 5
QUESTION = {"question": "Why?"}


def _wait_for(condition: Callable[[], bool]) -> None:
    """Wait until a condition holds, or fail."""
    deadline = time.monotonic() + WAIT_SECONDS
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


@pytest.fixture
def services() -> FakeServices:
    """Services the server uses. Tests replace the script."""
    return FakeServices()


@pytest.fixture
def client(services: FakeServices) -> Generator[httpx.Client, None, None]:
    """Client of a real server on a free port."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    app = create_app(WebSettings(port=port), services)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        _wait_for(lambda: server.started)
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=WAIT_SECONDS, trust_env=False) as http:
            yield http
    finally:
        server.should_exit = True
        thread.join(timeout=WAIT_SECONDS)
    assert not thread.is_alive()


def _is_free(client: httpx.Client) -> bool:
    """Whether no job is running."""
    return client.get("/api/status").json()["busy"] is False


def test_models_load_when_the_server_starts(client: httpx.Client, services: FakeServices) -> None:
    """The first question does not have to wait for the models."""
    assert services.warmed_up.wait(WAIT_SECONDS)
    assert services.stopped is not None and not services.stopped.is_set()


def test_disconnect_stops_the_answer(client: httpx.Client, services: FakeServices) -> None:
    """Closing the page closes the stream in its own thread, and the next question works."""
    threads: dict[str, int] = {}
    closed = threading.Event()

    def endless(stream: AnswerStream) -> Generator[str, None, None]:
        threads["ran"] = threading.get_ident()
        try:
            while not closed.wait(0.005):
                yield "word "
        finally:
            threads["closed"] = threading.get_ident()
            closed.set()

    services.pipeline.script = endless
    with client.stream("POST", "/api/chat", json=QUESTION) as reply:
        assert next(reply.iter_lines()) == "event: sources"
    assert closed.wait(WAIT_SECONDS)
    assert threads["ran"] == threads["closed"]

    _wait_for(lambda: _is_free(client))
    services.pipeline.script = good_answer
    assert parse_events(client.post("/api/chat", json=QUESTION).text)[-1][0] == "done"


def test_disconnect_before_the_first_word(client: httpx.Client, services: FakeServices) -> None:
    """Leaving while the model is still reading also frees the server."""
    started, go_on = threading.Event(), threading.Event()

    def slow(stream: AnswerStream) -> Generator[str, None, None]:
        started.set()
        go_on.wait(WAIT_SECONDS)
        while True:
            yield "word "

    services.pipeline.script = slow
    with client.stream("POST", "/api/chat", json=QUESTION):
        assert started.wait(WAIT_SECONDS)
    go_on.set()
    _wait_for(lambda: _is_free(client))


def test_second_question_is_busy(client: httpx.Client, services: FakeServices) -> None:
    """One answer at a time. Health and status still work."""
    finish = threading.Event()

    def waiting(stream: AnswerStream) -> Generator[str, None, None]:
        yield "first "
        finish.wait(WAIT_SECONDS)
        stream.set_validation(True, [])

    services.pipeline.script = waiting
    with client.stream("POST", "/api/chat", json=QUESTION) as reply:
        lines = reply.iter_lines()
        assert next(lines) == "event: sources"
        second = client.post("/api/chat", json=QUESTION)
        assert (second.status_code, second.json()["error"]["code"]) == (409, "busy")
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/status").json()["busy"] is True
        finish.set()
        assert "event: done" in list(lines)
    assert _is_free(client)


def test_server_is_free_when_done_arrives(client: httpx.Client) -> None:
    """The page can ask again as soon as it sees the last event."""
    for _ in range(20):
        with client.stream("POST", "/api/chat", json=QUESTION) as reply:
            assert reply.status_code == 200
            for line in reply.iter_lines():
                if line == "event: done":
                    assert _is_free(client)
