"""Serves the built page and the real API with a fake pipeline, for the browser tests."""

from __future__ import annotations

import hashlib
import tempfile
import time
from collections.abc import Generator
from pathlib import Path

import uvicorn

from api.main import create_app
from api.settings import WebSettings
from src.llm.usage import TokenUsage
from src.rag.answer_stream import AnswerStream
from src.rag.refusal import BLOCKED_QUESTION_REFUSAL
from tests.api_fakes import FakePipeline, FakeServices, FakeStore, Script, result
from tests.eval_fakes import write_results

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


def refused(stream: AnswerStream) -> Generator[str, None, None]:
    """Refusal of the question guard."""
    yield from stream.refuse("blocked_question", BLOCKED_QUESTION_REFUSAL, time.perf_counter())


def summary(stream: AnswerStream) -> Generator[str, None, None]:
    """Summary of a document with two sections."""
    stream.set_sources([])
    for step in (1, 2):
        stream.set_progress("read", step, 2)
        yield ""
        time.sleep(0.2)
    yield "The claim was dismissed."
    stream.set_validation(True, [])


class BrowserStore(FakeStore):
    """Keeps the documents of each collection apart."""

    def __init__(self) -> None:
        super().__init__()
        self.collections = ["default"]
        self.others: dict[str, list[dict]] = {}

    def switch_collection(self, name: str) -> None:
        """Open a collection with its own documents."""
        self.others[self.collection_name] = self.documents
        self.documents = self.others.get(name, [])
        super().switch_collection(name)


class BrowserServices(FakeServices):
    """Reports the open collection and the chosen model."""

    def status(self) -> dict:
        """Status like the real one."""
        return {**super().status(), "model": self.model, "collection": self.store.collection_name}

    @property
    def is_compare_ready(self) -> bool:
        """Only one collection has a copy, so the other tests see the page as it is by default."""
        return self.store.collection_name == "demo"

    @is_compare_ready.setter
    def is_compare_ready(self, value: bool) -> None:
        """Ignore the start value of the fake."""


def echo(question: str) -> Script:
    """Script of an answer that names its question."""

    def script(stream: AnswerStream) -> Generator[str, None, None]:
        stream.set_sources([result(filename="case.pdf", page=3)])
        yield f"Answer to {question}"
        stream._usage = TokenUsage(2, 1450, 120, 45.3, 1390, 4096, False)
        stream.set_latency(2300)
        stream.set_validation(True, [])

    return script


class BrowserPipeline(FakePipeline):
    """Picks the script by question, and stores documents in memory."""

    def __init__(self, store: FakeStore) -> None:
        super().__init__()
        self.store = store

    def ingest(self, file_path: str, original_name: str | None = None) -> object:
        """Store one entry per content, like the real pipeline."""
        document_id = hashlib.md5(Path(file_path).read_bytes()).hexdigest()
        self.store.delete_by_document_id(document_id)
        name = original_name or Path(file_path).name
        entry = {"document_id": document_id, "filename": name, "file_type": Path(name).suffix[1:], "chunk_count": 3}
        entry.update(document_type="article" if "article" in name else "judgment", document_type_by="model")
        self.store.documents.append(entry)
        return super().ingest(file_path, original_name)

    def query_stream(self, question: str, **options: object) -> AnswerStream:
        self.script = {"endless": endless, "unsafe": unsafe}.get(question) or echo(question)
        if question.startswith("Ignore") and options.get("refuse_injection"):
            self.script = refused
        return super().query_stream(question, **options)

    def summarize_document(self, document_id: str) -> AnswerStream:
        self.script = summary
        return super().summarize_document(document_id)


def main() -> None:
    """Serve until stopped."""
    services = BrowserServices()
    services.store = BrowserStore()
    services.pipeline = services.full = BrowserPipeline(services.store)
    settings = WebSettings(port=PORT)
    with tempfile.TemporaryDirectory() as folder:
        write_results(Path(folder))
        app = create_app(settings, services, evals_folder=Path(folder))
        uvicorn.run(app, host=settings.host, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
