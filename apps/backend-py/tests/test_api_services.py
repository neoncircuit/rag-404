"""Tests for building the pipeline, status and web settings."""

from __future__ import annotations

import threading
from unittest.mock import MagicMock

import pytest

from api import llm_models
from api import services as services_module
from api.services import PipelineServices
from api.settings import load_web_settings
from src.handlers.error_handler import InvalidArgumentError, ModelLoadError, OllamaConnectionError

CONFIG = {
    "backend": "ollama",
    "ollama": {"host": "http://ollama:11434", "default_model": "qwen2.5:7b"},
    "llama_cpp": {"default_model": "m.gguf", "n_ctx": 4096, "n_gpu_layers": 0, "n_threads": None},
}


@pytest.fixture
def llm() -> MagicMock:
    """LLM client with the default model installed."""
    fake = MagicMock()
    fake.list_models.return_value = [{"name": "qwen2.5:7b", "size_gb": 4.4}]
    fake.model_name = "qwen2.5:7b"
    return fake


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch, llm: MagicMock) -> MagicMock:
    """Replaces create_client() and everything that would load a model or a database."""
    create = MagicMock(return_value=llm)
    monkeypatch.setattr(llm_models, "create_client", create)
    monkeypatch.setattr(services_module, "get_model_config", lambda: CONFIG)
    for name in ("load_embedding", "ChromaVectorStore", "RAGPipeline"):
        monkeypatch.setattr(services_module, name, MagicMock())
    services_module.RAGPipeline.return_value.get_pipeline_stats.return_value = {
        "llm_model": "qwen2.5:7b",
        "collection_name": "docs",
        "document_count": 7,
    }
    return create


def test_pipeline_is_built_once_through_create_client(factory: MagicMock, llm: MagicMock) -> None:
    """The Ollama client comes from the project factory."""
    services = PipelineServices()
    assert services.get_pipeline() is services.get_pipeline()
    factory.assert_called_with("ollama", host="http://ollama:11434")
    llm.load_model.assert_called_once_with("qwen2.5:7b")


def test_llama_cpp_is_built_through_create_client(
    factory: MagicMock, llm: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The second backend works too, and its status does not ask Ollama."""
    monkeypatch.setattr(services_module, "get_model_config", lambda: {**CONFIG, "backend": "llama_cpp"})
    services = PipelineServices()
    assert services.status()["llm_reachable"] is False
    services.get_pipeline()
    factory.assert_called_once_with("llama_cpp", n_ctx=4096, n_gpu_layers=0, n_threads=None)
    llm.load_model.assert_called_once_with("m.gguf")
    assert services.status()["llm_reachable"] is True


def test_tracking_follows_the_configuration(factory: MagicMock) -> None:
    """MLflow is not switched off behind the user's back."""
    PipelineServices().get_pipeline()
    assert "mlflow_client" not in services_module.RAGPipeline.call_args.kwargs


def test_store_opens_once_without_loading_models(factory: MagicMock, llm: MagicMock) -> None:
    """Document reads and deletes need the store, not Ollama or the pipeline."""
    services = PipelineServices()
    store = services.get_store()
    assert services.get_store() is store
    services_module.ChromaVectorStore.assert_called_once_with()
    factory.assert_not_called()
    llm.list_models.assert_not_called()
    services_module.RAGPipeline.assert_not_called()


def test_store_does_not_wait_for_the_models(factory: MagicMock, llm: MagicMock) -> None:
    """Documents can be listed while a slow model is still loading."""
    loading, finish = threading.Event(), threading.Event()
    llm.load_model.side_effect = lambda _name: (loading.set(), finish.wait(5))
    services = PipelineServices()
    build = threading.Thread(target=services.get_pipeline)
    build.start()
    try:
        assert loading.wait(5)
        reader = threading.Thread(target=services.get_store, daemon=True)
        reader.start()
        reader.join(2)
        assert not reader.is_alive()
    finally:
        finish.set()
        build.join(5)


def test_pipeline_uses_the_store_opened_for_documents(factory: MagicMock) -> None:
    """The pipeline shares the store that list and delete use."""
    services = PipelineServices()
    store = services.get_store()
    services.get_pipeline()
    assert services_module.ChromaVectorStore.call_count == 1
    assert services_module.RAGPipeline.call_args.kwargs["vectorstore"] is store


@pytest.mark.parametrize("installed", [[], ["qwen2.5:7b-instruct"], ["other:latest"]])
def test_missing_model_is_never_downloaded(factory: MagicMock, llm: MagicMock, installed: list[str]) -> None:
    """load_model() pulls missing models, so it must not be reached."""
    llm.list_models.return_value = [{"name": name, "size_gb": 4.4} for name in installed]
    with pytest.raises(ModelLoadError):
        PipelineServices().get_pipeline()
    llm.load_model.assert_not_called()


@pytest.mark.parametrize("error", [OllamaConnectionError("host", "refused"), RuntimeError("timeout")])
def test_recovers_when_ollama_comes_back(factory: MagicMock, llm: MagicMock, error: Exception) -> None:
    """A failed build is not remembered, and a failed warm-up does not raise."""
    llm.list_models.side_effect = error
    services = PipelineServices()
    services.warm_up()
    with pytest.raises(OllamaConnectionError):
        services.get_pipeline()
    assert services.status()["ready"] is False
    assert services.status()["llm_reachable"] is False

    llm.list_models.side_effect = None
    services.get_pipeline()
    assert services.status()["ready"] is True


def test_warm_up_waits_for_ollama(factory: MagicMock, llm: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    """The page is ready without a first question when Ollama starts after the app."""
    monkeypatch.setattr("api.warm_up.RETRY_SECONDS", 0)
    installed = llm.list_models.return_value
    refused = OllamaConnectionError("host", "refused")
    llm.list_models.side_effect = [refused, refused, installed, installed]
    services = PipelineServices()
    services.warm_up(threading.Event())
    assert services.status()["ready"] is True


def test_warm_up_stops_with_the_server(factory: MagicMock, llm: MagicMock) -> None:
    """The server does not keep a thread that asks for ever."""
    llm.list_models.side_effect = OllamaConnectionError("host", "refused")
    stopped = threading.Event()
    stopped.set()
    PipelineServices().warm_up(stopped)
    assert llm.list_models.call_count == 1


def test_warm_up_does_not_repeat_other_failures(factory: MagicMock, llm: MagicMock) -> None:
    """A missing model does not appear by waiting."""
    llm.list_models.return_value = []
    PipelineServices().warm_up(threading.Event())
    assert llm.list_models.call_count == 1


def test_collection_is_known_without_a_model(factory: MagicMock, llm: MagicMock) -> None:
    """Documents can be changed without a model, so the page must know where."""
    llm.list_models.side_effect = OllamaConnectionError("host", "refused")
    services_module.ChromaVectorStore.return_value.collection_name = "default"
    services = PipelineServices()
    services.warm_up()
    assert (services.status()["ready"], services.status()["collection"]) == (False, "default")


def test_status_fields(factory: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    """Status has the contract's fields."""
    memory = {"available_gb": 4.0, "total_gb": 8.0, "used_gb": 4.0}
    monkeypatch.setattr(services_module, "get_system_memory", lambda: memory)
    monkeypatch.setattr(services_module, "get_gpu_memory", lambda: {"free_mb": 1, "total_mb": 2, "used_mb": 1})
    services = PipelineServices()
    services.get_pipeline()
    assert services.status() == {
        "ready": True,
        "backend": "ollama",
        "model": "qwen2.5:7b",
        "llm_reachable": True,
        "collection": "docs",
        "chunks": 7,
        "compare": False,
        "ram": {"available_gb": 4.0, "total_gb": 8.0},
        "gpu": {"free_mb": 1, "total_mb": 2},
    }


def test_full_pipeline_shares_the_models(factory: MagicMock, llm: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    """There is room for one language model, and a switched one must count for both setups."""
    services = PipelineServices()
    monkeypatch.setattr(services._full, "pipeline", MagicMock())
    assert services.get_full_pipeline() is services._full.pipeline.return_value
    store, embedding = services_module.ChromaVectorStore.return_value, services_module.load_embedding.return_value
    services._full.pipeline.assert_called_once_with(store, llm, embedding)


def test_status_survives_broken_parts(factory: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    """A part that is down is None, not an error."""
    services = PipelineServices()
    services.get_pipeline()
    services_module.RAGPipeline.return_value.get_pipeline_stats.side_effect = RuntimeError("database")
    for name in ("get_system_memory", "get_gpu_memory"):
        monkeypatch.setattr(services_module, name, MagicMock(side_effect=RuntimeError("driver")))
    status = services.status()
    assert (status["chunks"], status["ram"], status["gpu"]) == (None, None, None)
    assert status["model"] == "qwen2.5:7b"


def test_web_port_overrides_the_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """WEB_PORT wins, and the defaults match the contract."""
    monkeypatch.delenv("WEB_PORT", raising=False)
    assert (load_web_settings().host, load_web_settings().port) == ("127.0.0.1", 8404)
    monkeypatch.setenv("WEB_PORT", "9000")
    assert "http://127.0.0.1:9000" in load_web_settings().origins


@pytest.mark.parametrize("port", ["abc", "0", "65536"])
def test_bad_port_is_rejected(monkeypatch: pytest.MonkeyPatch, port: str) -> None:
    """A wrong port gives a clear error."""
    monkeypatch.setenv("WEB_PORT", port)
    with pytest.raises(InvalidArgumentError):
        load_web_settings()


def test_server_never_listens_on_the_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only this computer can be configured as the address."""
    monkeypatch.setattr("api.settings.get_model_config", lambda: {"web": {"host": "0.0.0.0"}})
    with pytest.raises(InvalidArgumentError):
        load_web_settings()


def test_container_listens_on_all_interfaces(monkeypatch: pytest.MonkeyPatch) -> None:
    """Container mode sets 0.0.0.0 without allowing it in the config."""
    monkeypatch.delenv("WEB_PORT", raising=False)
    assert load_web_settings().host == "127.0.0.1"
    assert load_web_settings(container=True).host == "0.0.0.0"
    monkeypatch.setattr("api.settings.get_model_config", lambda: {"web": {"host": "0.0.0.0"}})
    with pytest.raises(InvalidArgumentError):
        load_web_settings(container=True)


def test_dev_and_container_cannot_be_combined() -> None:
    """The two options are mutually exclusive."""
    with pytest.raises(InvalidArgumentError):
        load_web_settings(dev=True, container=True)


@pytest.mark.parametrize("argv", [["--dev", "--container"], ["--container", "--dev"]])
def test_cli_rejects_both_options(argv: list[str]) -> None:
    """argparse stops before loading anything."""
    from api.__main__ import parse_args

    with pytest.raises(SystemExit):
        parse_args(argv)
