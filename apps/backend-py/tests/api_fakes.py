"""Fakes and helpers shared by the web API tests."""

from __future__ import annotations

import json
import socket
import threading
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from types import SimpleNamespace

import uvicorn
from fastapi.testclient import TestClient

from api.main import create_app
from api.settings import WebSettings
from src.handlers.error_handler import CollectionChangedError
from src.rag.answer_stream import AnswerStream
from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult

BASE_URL = "http://127.0.0.1:8404"
WAIT_SECONDS = 5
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
    """Returns real AnswerStream objects driven by a script, and fakes ingest."""

    def __init__(self, script: Script = good_answer) -> None:
        self.script = script
        self.calls: list[tuple[str, dict]] = []
        self.ingest_calls: list[tuple[str, str | None]] = []
        self.ingest_error: Exception | None = None
        self.ingest_result = SimpleNamespace(chunks_created=3, time_elapsed=0.426)
        self.ingest_hook: Callable[[str, str | None], None] | None = None
        self.llm = SimpleNamespace(model_name="qwen2.5:7b", start_usage=lambda: None, usage=lambda: None)

    def query_stream(self, question: str, **options: object) -> AnswerStream:
        self.calls.append((question, options))
        return AnswerStream(self.script, self.llm)

    def summarize_document(self, document_id: str) -> AnswerStream:
        self.calls.append((document_id, {}))
        return AnswerStream(self.script, self.llm)

    def ingest(self, file_path: str, original_name: str | None = None) -> object:
        self.ingest_calls.append((file_path, original_name))
        if self.ingest_hook:
            self.ingest_hook(file_path, original_name)
        if self.ingest_error:
            raise self.ingest_error
        return self.ingest_result


class FakeStore:
    """In-memory stand-in for the vector store's document methods."""

    def __init__(self, documents: list[dict] | None = None) -> None:
        self.documents = [dict(item) for item in (documents or [])]
        self.deleted: list[str] = []
        self.error: Exception | None = None
        self.collection_name = "default"
        self.collections = ["work", "default"]

    def list_collections(self) -> list[str]:
        if self.error:
            raise self.error
        return list(self.collections)

    def create_collection(self, name: str) -> None:
        self.collections = [*self.collections, name]

    def switch_collection(self, name: str) -> None:
        self.collection_name = name

    def delete_collection(self, name: str) -> None:
        self.collections = [item for item in self.collections if item != name]

    def list_documents(self) -> list[dict]:
        if self.error:
            raise self.error
        return [dict(item) for item in self.documents]

    def update_document_metadata(self, document_id: str, values: dict[str, str]) -> int:
        if self.error:
            raise self.error
        matches = [item for item in self.documents if item["document_id"] == document_id]
        self.documents = [{**item, **values} if item in matches else item for item in self.documents]
        return sum(item.get("chunk_count", 1) for item in matches)

    def delete_by_document_id(self, document_id: str) -> int:
        if self.error:
            raise self.error
        matches = [item for item in self.documents if item["document_id"] == document_id]
        self.documents = [item for item in self.documents if item["document_id"] != document_id]
        self.deleted.append(document_id)
        return sum(item.get("chunk_count", 1) for item in matches)


class FakeServices:
    """Stands in for PipelineServices."""

    def __init__(self, script: Script = good_answer) -> None:
        self.pipeline = FakePipeline(script)
        self.full = FakePipeline(script)
        self.is_compare_ready = False
        self.store = FakeStore()
        self.error: Exception | None = None
        self.warmed_up = threading.Event()
        self.stopped: threading.Event | None = None
        self.model = "qwen2.5:7b"
        self.models = ["qwen2.5:7b", "llama3.2:3b"]

    def get_store(self) -> FakeStore:
        return self.store

    def check_collection(self, expected: str | None) -> None:
        if expected not in (None, self.store.collection_name):
            raise CollectionChangedError

    def get_pipeline(self) -> FakePipeline:
        if self.error:
            raise self.error
        return self.pipeline

    def get_full_pipeline(self) -> FakePipeline:
        return self.full

    def list_models(self) -> dict:
        if self.error:
            raise self.error
        return {
            "current": self.model,
            "models": [{"name": name, "size_gb": 4.4, "tested": name == "qwen2.5:7b"} for name in self.models],
        }

    def switch_model(self, name: str) -> bool:
        if self.error:
            raise self.error
        if name in self.models:
            self.model = self.pipeline.llm.model_name = self.full.llm.model_name = name
        return name in self.models

    def warm_up(self, stopped: threading.Event | None = None) -> None:
        self.stopped = stopped
        self.warmed_up.set()

    def status(self) -> dict:
        return {
            "ready": True,
            "backend": "ollama",
            "model": "qwen2.5:7b",
            "llm_reachable": True,
            "chunks": 4,
            "compare": self.is_compare_ready,
        }


def make_client(services: FakeServices, settings: WebSettings | None = None) -> TestClient:
    """Client for the app on its normal address. Server errors come back as replies."""
    return TestClient(create_app(settings or WebSettings(), services), base_url=BASE_URL, raise_server_exceptions=False)


def wait_for(condition: Callable[[], bool]) -> None:
    """Wait until a condition holds, or fail."""
    deadline = time.monotonic() + WAIT_SECONDS
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def free_port() -> int:
    """Find a local port nobody listens on."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@contextmanager
def local_server(services: FakeServices) -> Generator[int, None, None]:
    """Run the API on a real local port and give that port."""
    port = free_port()
    app = create_app(WebSettings(port=port), services)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        wait_for(lambda: server.started)
        yield port
    finally:
        server.should_exit = True
        thread.join(timeout=WAIT_SECONDS)
    assert not thread.is_alive()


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
