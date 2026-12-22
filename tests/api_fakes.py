"""Fakes and helpers shared by the web API tests."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Generator

from fastapi.testclient import TestClient

from apps.backend.main import create_app
from apps.backend.settings import WebSettings
from src.rag.answer_stream import AnswerStream
from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult

BASE_URL = "http://127.0.0.1:8404"
Script = Callable[[AnswerStream], Generator[str, None, None]]


def result(**metadata: object) -> RetrievalResult:
    """Build a retrieved chunk with the given metadata."""
    chunk = Chunk(content="x" * 600, document_id="d", chunk_id="c", chunk_index=0, metadata=metadata)
    return RetrievalResult(chunk=chunk, score=0.57)


def good_answer(stream: AnswerStream) -> Generator[str, None, None]:
    """Script of an ordinary answer."""
    stream.set_sources([result(filename="case.pdf", page=3)])
    yield "The court "
    yield "décidé. [1]"
    stream.set_validation(True, [])
    stream.set_latency(12.4)


class FakePipeline:
    """Returns real AnswerStream objects driven by a script."""

    def __init__(self, script: Script = good_answer) -> None:
        self.script = script
        self.calls: list[tuple[str, dict]] = []

    def query_stream(self, question: str, **options: object) -> AnswerStream:
        self.calls.append((question, options))
        return AnswerStream(self.script)


class FakeServices:
    """Stands in for PipelineServices."""

    def __init__(self, script: Script = good_answer) -> None:
        self.pipeline = FakePipeline(script)
        self.error: Exception | None = None
        self.warmed_up = threading.Event()

    def get_pipeline(self) -> FakePipeline:
        if self.error:
            raise self.error
        return self.pipeline

    def warm_up(self) -> None:
        self.warmed_up.set()

    def status(self) -> dict:
        return {
            "ready": True,
            "backend": "ollama",
            "model": "qwen2.5:7b",
            "llm_reachable": True,
            "chunks": 4,
        }


def make_client(services: FakeServices) -> TestClient:
    """Client for the app on its normal address. Server errors come back as replies."""
    return TestClient(create_app(WebSettings(), services), base_url=BASE_URL, raise_server_exceptions=False)


def parse_events(text: str) -> list[tuple[str, dict]]:
    """Split a reply into (event name, data) pairs."""
    events = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n")
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


def ask(client: TestClient, question: str = "What did the court decide?") -> list[tuple[str, dict]]:
    """Ask a question and return its events."""
    reply = client.post("/api/chat", json={"question": question})
    assert reply.status_code == 200, reply.text
    return parse_events(reply.text)
