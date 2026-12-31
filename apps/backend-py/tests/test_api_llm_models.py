"""Tests for listing and switching models of both backends."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from api import llm_models
from api import services as services_module
from api.services import PipelineServices
from config import get_model_config
from src.handlers.error_handler import ModelLoadError, OllamaConnectionError

OLLAMA = {"backend": "ollama", "ollama": {"host": "http://o", "default_model": "mistral"}}


class FakeOllama:
    """Client that knows which models are installed."""

    def __init__(self, names: list[str]) -> None:
        self.names = names
        self.model_name = ""
        self.model_loaded = False

    def list_models(self) -> list[dict]:
        return [{"name": name, "size_gb": 4.4} for name in self.names]

    def can_generate(self, name: str) -> bool:
        return "embed" not in name

    def load_model(self, name: str) -> None:
        self.model_name, self.model_loaded = name, True


class FakeLlamaCpp:
    """Client that records the order of loading and unloading."""

    def __init__(self) -> None:
        self.events: list[str] = []
        self.path = ""

    @property
    def model_loaded(self) -> bool:
        return bool(self.path)

    @property
    def model_name(self) -> str:
        return Path(self.path).stem

    def get_model_info(self) -> dict:
        return {"path": self.path}

    def unload_model(self) -> None:
        self.events.append("unload")
        self.path = ""

    def load_model(self, path: str) -> None:
        self.events.append(Path(path).stem)
        if "broken" in path:
            raise ModelLoadError(path, "damaged")
        self.path = path


@pytest.fixture
def use(monkeypatch: pytest.MonkeyPatch):
    """Replace the client and configuration."""

    def apply(client: object, config: dict) -> PipelineServices:
        monkeypatch.setattr(llm_models, "create_client", lambda *args, **kwargs: client)
        monkeypatch.setattr(services_module, "get_model_config", lambda: config)
        for name in ("load_embedding", "ChromaVectorStore", "RAGPipeline"):
            monkeypatch.setattr(services_module, name, MagicMock())
        return PipelineServices()

    return apply


def test_lists_models_that_can_answer(use) -> None:
    """The configured name has no tag, the list has."""
    services = use(FakeOllama(["mistral:latest", "nomic-embed-text:latest"]), OLLAMA)
    assert services.list_models() == {
        "current": "mistral:latest",
        "models": [{"name": "mistral:latest", "size_gb": 4.4, "tested": False}],
    }


def test_models_that_were_tested_are_marked(use) -> None:
    """The page warns about the others."""
    client = FakeOllama(["mistral:latest", "qwen2.5:7b"])
    services = use(client, {**OLLAMA, "web": {"tested_models": ["qwen2.5:7b"]}})
    assert [entry["tested"] for entry in services.list_models()["models"]] == [False, True]
    assert get_model_config()["web"]["tested_models"] == ["qwen2.5:7b"]


def test_switching_keeps_the_pipeline(use) -> None:
    """The pipeline holds the client, so the next question uses the new model."""
    client = FakeOllama(["mistral:latest", "qwen2.5:7b", "nomic-embed-text:latest"])
    services = use(client, OLLAMA)
    pipeline = services.get_pipeline()
    assert services.switch_model("qwen2.5:7b") is True
    assert client.model_name == "qwen2.5:7b"
    assert services.get_pipeline() is pipeline
    assert services.list_models()["current"] == "qwen2.5:7b"
    assert services.switch_model("nomic-embed-text:latest") is False
    assert services.switch_model("missing") is False
    assert client.model_name == "qwen2.5:7b"


def test_choosing_works_when_the_configured_model_is_missing(use) -> None:
    """Otherwise nobody could get out of that state in the page."""
    services = use(FakeOllama(["qwen2.5:7b"]), OLLAMA)
    with pytest.raises(ModelLoadError):
        services.get_pipeline()
    assert services.list_models()["current"] == "mistral"
    assert services.switch_model("qwen2.5:7b") is True
    services.get_pipeline()
    assert services.list_models()["current"] == "qwen2.5:7b"


def test_ollama_that_is_down_is_an_error(use) -> None:
    """The Ollama library raises its own ConnectionError."""
    client = FakeOllama([])
    client.list_models = MagicMock(side_effect=ConnectionError("Failed to connect"))
    services = use(client, OLLAMA)
    with pytest.raises(OllamaConnectionError):
        services.list_models()
    assert services.status()["llm_reachable"] is False


@pytest.fixture
def llama_config(tmp_path: Path) -> dict:
    """Folder with two usable files, a damaged one and one that is no model."""
    for name in ("one", "two", "broken"):
        (tmp_path / f"{name}.gguf").write_bytes(b"GGUF0000")
    (tmp_path / "fake.gguf").write_bytes(b"nope")
    llama = {"default_model": str(tmp_path / "one.gguf"), "n_ctx": 4096, "n_gpu_layers": 0}
    return {"backend": "llama_cpp", "llama_cpp": llama, "models_directory": str(tmp_path)}


def test_llama_cpp_frees_the_old_model_first(use, llama_config: dict) -> None:
    """Two models rarely fit in memory. No path is sent."""
    client = FakeLlamaCpp()
    services = use(client, llama_config)
    assert services.list_models()["current"] == "one"
    services.get_pipeline()
    assert services.switch_model("two") is True
    assert client.events == ["one", "unload", "two"]
    reply = services.list_models()
    assert reply["current"] == "two"
    assert [entry["name"] for entry in reply["models"]] == ["broken", "one", "two"]
    assert all(set(entry) == {"name", "size_gb", "tested"} for entry in reply["models"])


def test_llama_cpp_goes_back_when_the_new_model_fails(use, llama_config: dict) -> None:
    """The user can go on asking questions."""
    client = FakeLlamaCpp()
    services = use(client, llama_config)
    services.get_pipeline()
    with pytest.raises(ModelLoadError):
        services.switch_model("broken")
    assert client.model_name == "one"
    assert services.list_models()["current"] == "one"
