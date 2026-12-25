"""Tests for the demo preparation, against the real API with a fake pipeline."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import prepare_demo
from scripts.demo_steps import COLLECTION
from scripts.local_app import LocalApp
from scripts.prepare_demo import main, prepare
from src.handlers.error_handler import DemoError, ModelLoadError
from src.rag.answer_stream import AnswerStream
from src.rag.refusal import LOW_CONFIDENCE_REFUSAL
from tests.api_fakes import FakePipeline, free_port, good_answer, local_server, result
from tests.serve_fake_page import BrowserPipeline, BrowserServices, BrowserStore

SECRET = {"document_id": "secret", "filename": "client.pdf", "file_type": "pdf", "chunk_count": 9}


class DemoPipeline(BrowserPipeline):
    """Stores documents like the browser tests, but answers with a script the test chooses."""

    def query_stream(self, question: str, **options: object) -> AnswerStream:
        """Answer with ``self.script``."""
        return FakePipeline.query_stream(self, question, **options)


@pytest.fixture
def services() -> BrowserServices:
    """Services whose default collection holds a document of the user."""
    services = BrowserServices()
    services.store = BrowserStore()
    services.store.documents = [dict(SECRET)]
    services.pipeline = DemoPipeline(services.store)
    return services


@pytest.fixture
def app(services: BrowserServices) -> Generator[LocalApp, None, None]:
    """The running app."""
    with local_server(services) as port:
        yield LocalApp("127.0.0.1", port)


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    """A sample document with a name that needs encoding."""
    path = tmp_path / "Fall Müller.txt"
    path.write_text("The court dismissed the claim.", encoding="utf-8")
    return path


@pytest.fixture
def kept() -> list[str]:
    """Models that were asked to stay loaded."""
    return []


def test_new_collection_with_the_article_and_an_answer(app, services, sample, kept) -> None:
    """The user's own collection is not changed."""
    report = prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)

    store = services.store
    assert store.collection_name == COLLECTION
    assert [item["filename"] for item in store.documents] == [sample.name]
    assert store.others["default"] == [SECRET]
    assert len(services.pipeline.calls) == 1
    assert [name for _, name in services.full.ingest_calls] == [sample.name]
    assert len(services.full.calls) == 1
    assert kept == ["qwen2.5:7b"]
    assert (report.model, report.chunks, report.warnings) == ("qwen2.5:7b", 3, ())


def test_second_run_keeps_one_copy(app, services, sample, kept) -> None:
    """Preparing twice before a demo does no harm."""
    for _ in range(2):
        prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert len(services.store.documents) == 1
    assert services.store.collections.count(COLLECTION) == 1


def test_a_collection_with_other_documents_is_left_alone(app, services, sample, kept) -> None:
    """Someone may already use the name for their own work."""
    services.store.collections.append(COLLECTION)
    services.store.others[COLLECTION] = [dict(SECRET)]
    with pytest.raises(DemoError, match="client.pdf"):
        prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert services.store.collection_name == "default"
    assert services.store.others[COLLECTION] == [SECRET]
    assert services.pipeline.ingest_calls == []


def test_compare_that_cannot_be_prepared_is_only_a_warning(app, services, sample, kept) -> None:
    """The other steps of the demo work without the view."""
    services.full.ingest_error = ModelLoadError("re-ranker", "missing")
    report = prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert [text.split(":")[0] for text in report.warnings] == ["The Compare view is not ready"]
    assert services.store.collection_name == COLLECTION


def test_a_copy_with_other_documents_is_left_alone(app, services, sample, kept) -> None:
    """The name of the copy may be in use too."""
    services.store.collections.append("demo-full")
    services.store.others["demo-full"] = [dict(SECRET)]
    report = prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert "client.pdf" in report.warnings[0]
    assert services.full.ingest_calls == []
    assert services.store.collection_name == COLLECTION


def refused(stream: AnswerStream) -> Generator[str, None, None]:
    """A question the app does not answer."""
    stream.set_sources([result(filename="a.pdf")])
    stream.set_refusal("low_confidence")
    yield LOW_CONFIDENCE_REFUSAL


def without_sources(stream: AnswerStream) -> Generator[str, None, None]:
    """An answer from nothing."""
    stream.set_sources([])
    yield "The court decided."
    stream.set_validation(True, [])


def empty(stream: AnswerStream) -> Generator[str, None, None]:
    """A model that writes nothing."""
    stream.set_sources([result(filename="a.pdf")])
    yield " "
    stream.set_validation(True, [])


def broken(stream: AnswerStream) -> Generator[str, None, None]:
    """A model that stops half way."""
    yield "The "
    raise ModelLoadError("m", "gone")


@pytest.mark.parametrize(
    ("script", "message"),
    [(refused, "refused"), (without_sources, "no sources"), (empty, "empty"), (broken, "failed")],
)
def test_a_bad_first_answer_is_not_ready(app, services, sample, kept, script, message) -> None:
    """Better to hear it before the demo than during it."""
    services.pipeline.script = script
    with pytest.raises(DemoError, match=message):
        prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)


def test_a_safety_warning_is_passed_on(app, services, sample, kept) -> None:
    """The page would show it during the demo too."""

    def suspicious(stream: AnswerStream) -> Generator[str, None, None]:
        yield from good_answer(stream)
        stream.set_validation(False, ["Off-topic"])

    services.pipeline.script = suspicious
    report = prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert any("Off-topic" in warning for warning in report.warnings)


def test_busy_app(app, services, sample, kept) -> None:
    """Another job is running, here an upload."""
    refusals = []

    def meanwhile(*_: object) -> None:
        with pytest.raises(DemoError, match="Another job is running") as caught:
            prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
        refusals.append(caught.value)

    services.pipeline.ingest_hook = meanwhile
    app.call("POST", "/api/documents", sample.read_bytes(), {"X-Filename": "a.txt"})
    assert len(refusals) == 1


def test_waits_until_the_models_are_loaded(app, services, sample, kept, monkeypatch) -> None:
    """The script may start before the app is ready."""
    states = iter([{"ready": False}, {"ready": False, "llm_reachable": False}, {}])
    real = services.status
    services.status = lambda: {**real(), **next(states, {})}
    monkeypatch.setattr(prepare_demo, "POLL_SECONDS", 0.01)
    prepare(app, sample, wait_seconds=5, keep_loaded=kept.append)
    assert next(states, None) is None


@pytest.mark.parametrize(("reachable", "message"), [(False, "Ollama does not answer"), (True, "did not load")])
def test_models_that_never_load(app, services, sample, kept, reachable, message) -> None:
    """The message says what to look at."""
    real = services.status
    services.status = lambda: {**real(), "ready": False, "llm_reachable": reachable}
    with pytest.raises(DemoError, match=message):
        prepare(app, sample, wait_seconds=0, keep_loaded=kept.append)
    assert services.store.collections == ["default"]


def test_llama_cpp_has_nothing_to_keep(app, services, sample, kept) -> None:
    """The model lives in the app and stays there."""
    real = services.status
    services.status = lambda: {**real(), "backend": "llama_cpp"}
    prepare(app, sample, wait_seconds=1, keep_loaded=kept.append)
    assert kept == []


def test_model_that_cannot_be_kept_is_only_a_warning(app, sample) -> None:
    """The demo works, the first question after a break is slow."""

    def fail(_model: str) -> None:
        raise ModelLoadError("m", "gone")

    report = prepare(app, sample, wait_seconds=1, keep_loaded=fail)
    assert any("may unload" in warning for warning in report.warnings)


@pytest.mark.parametrize("is_starting", [False, True])
def test_app_that_is_not_running(sample, kept, monkeypatch, is_starting) -> None:
    """Waiting only makes sense when run.sh has just started the app."""
    # Own clock: Windows needs 2 seconds to refuse a connection, so real time would run out first
    pauses: list[float] = []
    clock = SimpleNamespace(monotonic=lambda: sum(pauses), sleep=pauses.append)
    monkeypatch.setattr(prepare_demo, "time", clock)
    with pytest.raises(DemoError, match=r"run\.sh"):
        prepare(LocalApp("127.0.0.1", free_port()), sample, 2, kept.append, is_starting=is_starting)
    assert pauses == ([prepare_demo.POLL_SECONDS] * 2 if is_starting else [])


def test_missing_sample_is_noticed_before_waiting(tmp_path, kept) -> None:
    """Nothing is created for a demo that cannot work."""
    with pytest.raises(DemoError, match="nothere.pdf"):
        prepare(LocalApp("127.0.0.1", free_port()), tmp_path / "nothere.pdf", wait_seconds=60, keep_loaded=kept.append)


@pytest.mark.parametrize("works", [True, False])
def test_exit_code_and_last_line(app, sample, monkeypatch, capsys, works) -> None:
    """run.sh starts it in the background, so the text has to say how it ended."""
    monkeypatch.setenv("WEB_PORT", str(app.port))
    monkeypatch.setattr(prepare_demo, "SAMPLE", sample if works else sample.with_name("nothere.pdf"))
    monkeypatch.setattr(prepare_demo, "keep_model_loaded", lambda _model: None)
    assert main([]) == (0 if works else 1)
    output = capsys.readouterr()
    if works:
        assert f"Demo ready: http://127.0.0.1:{app.port}" in output.out
    else:
        assert "Demo NOT ready" in output.err and "nothere.pdf" in output.err
