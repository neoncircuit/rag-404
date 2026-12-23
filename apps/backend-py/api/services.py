"""
Builds the RAG pipeline on demand and reports the state of its parts.
"""

import threading
from collections.abc import Callable
from typing import TypeVar

from config import get_model_config
from src.handlers.error_handler import ModelLoadError, OllamaConnectionError
from src.llm.base import LocalLLMBase
from src.llm.embedding_client import LocalEmbeddingClient
from src.llm.utils import create_client
from src.rag.pipeline import RAGPipeline
from src.rag.vectorstore import ChromaVectorStore
from src.utils.logger import get_logger
from src.utils.resource_monitor import get_gpu_memory, get_system_memory

logger = get_logger(__name__)

T = TypeVar("T")


class PipelineServices:
    """
    Holds one pipeline. A failed build is not remembered, so the next request tries again.
    """

    def __init__(self) -> None:
        """
        Prepare the services without loading anything.
        """
        self._pipeline: RAGPipeline | None = None
        self._store: ChromaVectorStore | None = None
        self._build_lock = threading.Lock()
        # Separate, so documents can be listed while the models are still loading
        self._store_lock = threading.Lock()

    def get_store(self) -> ChromaVectorStore:
        """
        Return the vector store, opening it on the first call. Needs no model.

        Returns:
            The shared vector store.
        """
        with self._store_lock:
            if self._store is None:
                self._store = ChromaVectorStore()
            return self._store

    def get_pipeline(self) -> RAGPipeline:
        """
        Return the pipeline, building it on the first call. Slow, so call it from a worker thread.

        Returns:
            The shared pipeline.
        """
        with self._build_lock:
            if self._pipeline is None:
                self._pipeline = _build_pipeline(self.get_store())
            return self._pipeline

    def warm_up(self) -> None:
        """
        Build the pipeline ahead of the first question. A failure is only logged.
        """
        try:
            self.get_pipeline()
        except Exception as err:
            logger.warning("Warm-up failed, will retry on the first question: %s", err)

    def status(self) -> dict:
        """
        Describe the server. A part that cannot be read is reported as None.

        Returns:
            Status fields from ``docs/web_api.md``, except ``busy``.
        """
        config = get_model_config()
        backend = config.get("backend", "ollama")
        pipeline = self._pipeline
        stats = _or_none(pipeline.get_pipeline_stats) if pipeline else None
        stats = stats or {}
        ram = _or_none(get_system_memory)
        gpu = _or_none(get_gpu_memory)
        return {
            "ready": pipeline is not None,
            "backend": backend,
            "model": stats.get("llm_model") or config[backend]["default_model"],
            "llm_reachable": _ollama_reachable(config) if backend == "ollama" else pipeline is not None,
            "collection": stats.get("collection_name"),
            "chunks": stats.get("document_count"),
            "ram": {key: ram[key] for key in ("available_gb", "total_gb")} if ram else None,
            "gpu": {key: gpu[key] for key in ("free_mb", "total_mb")} if gpu else None,
        }


def _or_none(read: Callable[[], T]) -> T | None:
    """
    Read one status value without letting a failure reach the caller.

    Args:
        read: Function that returns the value.

    Returns:
        The value, or None if reading it failed.
    """
    try:
        return read()
    except Exception as err:
        logger.warning("Status value unavailable: %s", err)
        return None


def _ollama_reachable(config: dict) -> bool:
    """
    Check whether Ollama answers.

    Args:
        config: Model configuration.

    Returns:
        True if it listed its models.
    """
    return _or_none(create_client("ollama", host=config["ollama"]["host"]).list_models) is not None


def _build_pipeline(store: ChromaVectorStore) -> RAGPipeline:
    """
    Load the models and assemble the pipeline around the shared store.

    Args:
        store: Vector store already opened by ``PipelineServices``.

    Returns:
        A ready pipeline.
    """
    config = get_model_config()
    embedding_config = config.get("embedding", {})
    llm = _load_llm(config)
    embedding = LocalEmbeddingClient(
        model_name=embedding_config.get("default_model", "all-MiniLM-L6-v2"),
        cache_dir=embedding_config.get("model_cache_dir"),
    )
    embedding.load_model()
    return RAGPipeline(llm_client=llm, embedding_client=embedding, vectorstore=store)


def _load_llm(config: dict) -> LocalLLMBase:
    """
    Create the configured backend and load its default model.

    Args:
        config: Model configuration.

    Returns:
        Client with a loaded model.
    """
    if config.get("backend", "ollama") == "ollama":
        host, model = config["ollama"]["host"], config["ollama"]["default_model"]
        llm = create_client("ollama", host=host)
        _require_installed(llm, host, model)
    else:
        llama = config["llama_cpp"]
        model = llama["default_model"]
        llm = create_client(
            "llama_cpp", n_ctx=llama["n_ctx"], n_gpu_layers=llama["n_gpu_layers"], n_threads=llama.get("n_threads")
        )
    llm.load_model(model)
    return llm


def _require_installed(llm: LocalLLMBase, host: str, model: str) -> None:
    """
    Stop before ``load_model()``, which downloads a missing Ollama model.

    Args:
        llm: Ollama client.
        host: Ollama address, for the error.
        model: Model that must be installed.
    """
    try:
        names = {entry["name"] for entry in llm.list_models()}
    except OllamaConnectionError:
        raise
    except Exception as err:
        raise OllamaConnectionError(host, str(err)) from err
    if model not in names and f"{model}:latest" not in names:
        raise ModelLoadError(model, "not installed in Ollama")
