"""Serves the built page and the real API with a fake pipeline, for the browser tests."""

from __future__ import annotations

import time
from collections.abc import Generator

import uvicorn

from apps.backend.main import create_app
from apps.backend.settings import WebSettings
from src.rag.answer_stream import AnswerStream
from tests.api_fakes import FakePipeline, FakeServices, Script, result

PORT = 8415  # Also in apps/frontend-ts/playwright.config.ts


def endless(stream: AnswerStream) -> Generator[str, None, None]:
    """Write until the browser stops the answer."""
    stream.set_sources([result(filename="case.pdf", page=3)])
    while True:
        yield "word "
        time.sleep(0.02)


def unsafe(stream: AnswerStream) -> Generator[str, None, None]:
    """Answer with markup that must stay text."""
    stream.set_sources([])
    yield '<img src="http://example.com/a"><script>window.unsafe = true</script>'
    stream.set_validation(True, [])


def echo(question: str) -> Script:
    """Script of an answer that names its question."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        stream.set_sources([result(filename="case.pdf", page=3)])
        yield f"Answer to {question}"
        stream.set_validation(True, [])

    return script


class BrowserPipeline(FakePipeline):
    """Picks the script by question."""

    def query_stream(self, question: str, **options: object) -> AnswerStream:
        self.script = {"endless": endless, "unsafe": unsafe}.get(question) or echo(question)
        return super().query_stream(question, **options)


def main() -> None:
    """Serve until stopped."""
    services = FakeServices()
    services.pipeline = BrowserPipeline()
    settings = WebSettings(port=PORT)
    uvicorn.run(create_app(settings, services), host=settings.host, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
