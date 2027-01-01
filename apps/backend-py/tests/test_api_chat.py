"""Tests for the events and errors of POST /api/chat."""

from __future__ import annotations

import logging
from collections.abc import Generator

import pytest

from api.answers import CHECK_NOT_RUN
from api.events import describe_source
from src.handlers.error_handler import (
    ContentSanitizationError,
    ModelLoadError,
    OllamaConnectionError,
    SecurityValidationError,
)
from src.rag.answer_stream import AnswerStream
from tests.api_fakes import FakeServices, ask, make_client, result

SECRET = "secret /home/james/case.pdf"


def _failing(error: Exception, *tokens: str):
    """Script that raises after the given tokens."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        yield from tokens
        raise error

    return script


def test_good_question_gives_sources_tokens_done() -> None:
    """Events arrive in order with the contract's fields."""
    services = FakeServices()
    events = ask(make_client(services))

    assert [name for name, _ in events] == ["sources", "token", "token", "done"]
    assert events[0][1]["sources"] == [
        {
            "index": 1,
            "filename": "case.pdf",
            "page": 3,
            "score": 0.57,
            "snippet": "x" * 500,
            "ocr_backend": None,
            "region": None,
        }
    ]
    assert events[0][1]["model"] == "qwen2.5:7b"
    assert "".join(data["text"] for name, data in events if name == "token") == "The court décidé. [1]"
    validation = {"passed": True, "warnings": []}
    assert events[-1][1] == {
        "refusal": None,
        "validation": validation,
        "latency_ms": 12,
        "usage": None,
        "model": "qwen2.5:7b",
    }


def test_question_history_and_settings_reach_the_pipeline() -> None:
    """The pipeline receives every option of the request."""
    services = FakeServices()
    history = [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": ""}]
    settings = {"domain": "legal", "temperature": 0.5, "max_tokens": 100, "n_results": 3, "min_confidence": 0.4}
    body = {"question": "Why?", "history": history, "settings": settings}
    assert make_client(services).post("/api/chat", json=body).status_code == 200

    options = {key: value for key, value in settings.items() if key != "domain"}
    expected = {
        **options,
        "system_prompt": "legal",
        "history": history,
        "refuse_injection": None,
        "document_types": None,
    }
    assert services.pipeline.calls == [("Why?", expected)]


@pytest.mark.parametrize("wanted", [True, False])
def test_guard_value_reaches_the_pipeline(wanted: bool) -> None:
    """The page decides per question whether an order to ignore the sources is refused."""
    services = FakeServices()
    body = {"question": "Why?", "settings": {"refuse_injection": wanted}}
    assert make_client(services).post("/api/chat", json=body).status_code == 200
    assert services.pipeline.calls[0][1]["refuse_injection"] is wanted


@pytest.mark.parametrize("value", ["false", 0])
def test_guard_value_must_be_true_or_false(value: object) -> None:
    """A guess could switch the check off."""
    body = {"question": "Why?", "settings": {"refuse_injection": value}}
    assert make_client(FakeServices()).post("/api/chat", json=body).status_code == 422


def test_refusal_has_empty_sources() -> None:
    """A low-confidence refusal is marked and has no sources."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        stream.set_refusal("low_confidence")
        stream.set_validation(True, [])
        yield "I don't have enough confidence."

    events = ask(make_client(FakeServices(script)))
    assert events[0] == ("sources", {"sources": [], "model": None})
    assert events[-1][1]["refusal"] == "low_confidence"


def test_failed_safety_check_is_reported() -> None:
    """Layer 4 warnings reach the page."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        yield "text"
        stream.set_validation(False, ["High topic divergence score"])

    events = ask(make_client(FakeServices(script)))
    assert events[-1][1]["validation"] == {"passed": False, "warnings": ["High topic divergence score"]}


def test_safety_check_that_did_not_run_is_not_passed() -> None:
    """A missing layer 4 result fails closed."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        yield "text"

    events = ask(make_client(FakeServices(script)))
    assert events[-1][1]["validation"] == {"passed": False, "warnings": [CHECK_NOT_RUN]}


def test_answer_without_text_still_sends_sources() -> None:
    """Sources are sent exactly once even with no tokens."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        stream.set_sources([result(filename="a.pdf")])
        stream.set_validation(True, [])
        yield from ()

    assert [name for name, _ in ask(make_client(FakeServices(script)))] == ["sources", "done"]


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (SecurityValidationError("layer", SECRET), "blocked_content"),
        (ContentSanitizationError("layer", SECRET), "blocked_content"),
        (OllamaConnectionError("host", SECRET), "llm_unavailable"),
        (RuntimeError(SECRET), "internal"),
    ],
)
def test_error_during_answer(error: Exception, code: str) -> None:
    """An error ends the stream with one safe error event, and the next question works."""
    services = FakeServices(_failing(error))
    client = make_client(services)
    events = ask(client)
    assert [name for name, _ in events] == ["error"]
    assert events[0][1]["code"] == code
    assert "secret" not in str(events)

    services.pipeline.script = _failing(error, "partial")
    assert [name for name, _ in ask(client)] == ["sources", "token", "error"]

    services.pipeline.script = FakeServices().pipeline.script
    assert ask(client)[-1][0] == "done"


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (OllamaConnectionError("host", SECRET), 503, "llm_unavailable"),
        (ModelLoadError("model", SECRET), 503, "llm_unavailable"),
        (RuntimeError(SECRET), 500, "internal"),
    ],
)
def test_error_during_setup(error: Exception, status: int, code: str) -> None:
    """A failed setup is a normal error reply, and works once the cause is gone."""
    services = FakeServices()
    services.error = error
    client = make_client(services)
    reply = client.post("/api/chat", json={"question": "Why?"})
    assert (reply.status_code, reply.json()["error"]["code"]) == (status, code)
    assert "secret" not in reply.text

    services.error = None
    assert ask(client)[-1][0] == "done"


def test_unexpected_error_is_logged(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    """Details that are hidden from the page are in the log."""
    monkeypatch.setattr("api.errors.logger", logging.getLogger("api-test"))
    ask(make_client(FakeServices(_failing(RuntimeError(SECRET)))))
    assert SECRET in caplog.text


@pytest.mark.parametrize("source", ["/home/james/private/case.pdf", "C:\\Users\\james\\private\\case.pdf"])
def test_source_path_is_never_sent(source: str) -> None:
    """Only the file name leaves the server, on Linux and Windows."""
    for described in (describe_source(1, result(source=source)), describe_source(1, result(filename=source))):
        assert described["filename"] == "case.pdf"
        assert "private" not in str(described)
