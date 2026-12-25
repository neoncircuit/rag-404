"""Tests on a real local server: disconnects, the busy reply and start-up."""

from __future__ import annotations

import threading
from collections.abc import Generator

import httpx
import pytest

from src.rag.answer_stream import AnswerStream
from tests.api_fakes import WAIT_SECONDS, FakeServices, good_answer, local_server, parse_events, wait_for

QUESTION = {"question": "Why?"}


@pytest.fixture
def services() -> FakeServices:
    """Services the server uses. Tests replace the script."""
    return FakeServices()


@pytest.fixture
def client(services: FakeServices) -> Generator[httpx.Client, None, None]:
    """Client of a real server on a free port."""
    with (
        local_server(services) as port,
        httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=WAIT_SECONDS, trust_env=False) as http,
    ):
        yield http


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

    wait_for(lambda: _is_free(client))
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
    wait_for(lambda: _is_free(client))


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
