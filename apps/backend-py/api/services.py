"""
Builds the RAG pipeline on demand and reports the state of its parts.
"""

import threading
from collections.abc import Callable
from typing import TypeVar

from api.llm_models import default_model, find_model, installed_models, load_llm, ollama_answers, switch_llm
from api.pipelines import FullCopy, load_embedding
from api.warm_up import build_early
from config import get_model_config
from src.handlers.error_handler import CollectionChangedError
from src.llm.base import LocalLLMBase
from src.llm.embedding_client import LocalEmbeddingClient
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
        self._llm: LocalLLMBase | None = None
        self._model: str | None = None  # Chosen in the page, None for the configured one
        self._embedding: LocalEmbeddingClient | None = None
        self._full = FullCopy()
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

    def check_collection(self, expected: str | None) -> None:
        """
        Refuse work meant for another collection. Call it while holding the job lock.

        Args:
            expected: Collection the page shows, or None if it does not know yet.
        """
        if expected is not None and expected != self.get_store().collection_name:
            raise CollectionChangedError

    def get_pipeline(self) -> RAGPipeline:
        """
        Return the pipeline, building it on the first call. Slow, so call it from a worker thread.

        Returns:
            The shared pipeline.
        """
        with self._build_lock:
            if self._pipeline is None:
                self._build(self._model)
            return self._pipeline

    def _build(self, model: str | None) -> None:
        """
        Load the models and assemble the pipeline. The caller holds the build lock.

        Args:
            model: Name of an installed model, or None for the configured one.
        """
        config = get_model_config()
        store = self.get_store()
        llm = load_llm(config, model)
        self._embedding = load_embedding(config)
        self._pipeline = RAGPipeline(llm_client=llm, embedding_client=self._embedding, vectorstore=store)
        self._llm = llm

    def get_full_pipeline(self) -> RAGPipeline:
        """
        Return the pipeline that answers as ``full``. Call it while holding the job lock.

        Returns:
            Pipeline on the copy of the open collection.
        """
        self.get_pipeline()
        return self._full.pipeline(self.get_store(), self._llm, self._embedding)

    @property
    def is_compare_ready(self) -> bool:
        """
        Whether the open collection has a matching copy for ``full``.
        """
        return FullCopy.is_ready(self.get_store())

    def list_models(self) -> dict:
        """
        List the models that can answer. Works without a pipeline.

        Returns:
            Body of ``GET /api/models``.
        """
        config = get_model_config()
        models = installed_models(config)
        loaded = self._llm.model_name if self._llm else None
        current = loaded or self._model or default_model(config)
        found = find_model(models, current)
        tested = config.get("web", {}).get("tested_models") or []
        return {
            "current": found["name"] if found else current,
            "models": [
                {"name": entry["name"], "size_gb": entry["size_gb"], "tested": entry["name"] in tested}
                for entry in models
            ],
        }

    def switch_model(self, name: str) -> bool:
        """
        Load another installed model. Also works when the configured one is missing.

        Args:
            name: Name from ``list_models()``.

        Returns:
            False if there is no such model.
        """
        config = get_model_config()
        entry = next((item for item in installed_models(config) if item["name"] == name), None)
        if entry is None:
            return False
        with self._build_lock:
            if self._llm is None:
                self._build(entry["path"])
            else:
                switch_llm(self._llm, entry["path"])
            self._model = entry["path"]
        return True

    def warm_up(self, stopped: threading.Event | None = None) -> None:
        """
        Build the pipeline ahead of the first question. A failure is only logged.

        Args:
            stopped: Set when the server stops. If given, wait for an Ollama that is not running yet.
        """
        build_early(self.get_pipeline, stopped)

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
            "model": stats.get("llm_model") or default_model(config),
            "llm_reachable": bool(_or_none(lambda: ollama_answers(config)))
            if backend == "ollama"
            else pipeline is not None,
            # Documents can be changed before the models are ready
            "collection": stats.get("collection_name") or (self._store.collection_name if self._store else None),
            "chunks": stats.get("document_count"),
            "compare": bool(self._store and _or_none(lambda: self.is_compare_ready)),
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
