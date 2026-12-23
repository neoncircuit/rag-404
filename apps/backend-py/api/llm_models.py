"""
Finds, loads and switches the local language models of both backends. Never downloads one.
"""

from __future__ import annotations

from pathlib import Path

from src.handlers.error_handler import ModelLoadError, OllamaConnectionError
from src.llm.base import LocalLLMBase
from src.llm.utils import create_client, list_available_models
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _backend(config: dict) -> str:
    """
    Read the configured backend.
    """
    return config.get("backend", "ollama")


def default_model(config: dict) -> str:
    """
    Name the configured model as the page shows it.

    Args:
        config: Model configuration.

    Returns:
        Ollama name, or the file name without folder and ending.
    """
    name = config[_backend(config)]["default_model"]
    return name if _backend(config) == "ollama" else Path(name).stem


def installed_models(config: dict) -> list[dict]:
    """
    List the models that can answer.

    Args:
        config: Model configuration.

    Returns:
        Entries with ``name``, ``size_gb`` and ``path``, which is what ``load_model()`` needs. Do not send ``path``.

    Raises:
        OllamaConnectionError: If Ollama does not answer.
    """
    if _backend(config) != "ollama":
        return [entry for entry in list_available_models(config["models_directory"]) if entry["valid"]]
    host = config["ollama"]["host"]
    client = create_client("ollama", host=host)
    try:
        models = [entry for entry in client.list_models() if client.can_generate(entry["name"])]
    except OllamaConnectionError:
        raise
    except Exception as err:
        raise OllamaConnectionError(host, str(err)) from err
    return [{"name": entry["name"], "size_gb": entry["size_gb"], "path": entry["name"]} for entry in models]


def ollama_answers(config: dict) -> bool:
    """
    Check whether Ollama answers, without asking about each model.

    Args:
        config: Model configuration.

    Returns:
        True. A failure is raised.
    """
    create_client("ollama", host=config["ollama"]["host"]).list_models()
    return True


def find_model(models: list[dict], name: str) -> dict | None:
    """
    Find a model by the name used in the configuration, where ``:latest`` may be missing.

    Args:
        models: Entries from ``installed_models()``.
        name: Name to look for.

    Returns:
        The entry, or None.
    """
    return next((entry for entry in models if entry["name"] in (name, f"{name}:latest")), None)


def load_llm(config: dict, model: str | None = None) -> LocalLLMBase:
    """
    Create the configured backend and load a model.

    Args:
        config: Model configuration.
        model: ``path`` of an installed model, or None for the configured one.

    Returns:
        Client with a loaded model.

    Raises:
        ModelLoadError: If the model is not installed.
    """
    if _backend(config) == "ollama":
        name = model or config["ollama"]["default_model"]
        # load_model() downloads a missing model
        if find_model(installed_models(config), name) is None:
            raise ModelLoadError(name, "not installed in Ollama")
        llm = create_client("ollama", host=config["ollama"]["host"])
    else:
        llama = config["llama_cpp"]
        name = model or llama["default_model"]
        llm = create_client(
            "llama_cpp", n_ctx=llama["n_ctx"], n_gpu_layers=llama["n_gpu_layers"], n_threads=llama.get("n_threads")
        )
    llm.load_model(name)
    return llm


def switch_llm(llm: LocalLLMBase, model: str) -> None:
    """
    Load another model on a client that is in use, so everything that holds the client follows.

    Args:
        llm: Client with a loaded model.
        model: ``path`` of an installed model.
    """
    get_info = getattr(llm, "get_model_info", None)  # llama.cpp only
    if get_info is None or not llm.model_loaded:
        llm.load_model(model)  # Ollama frees the memory of the old model itself
        return
    old = get_info()["path"]
    # Two models rarely fit in memory together
    llm.unload_model()
    try:
        llm.load_model(model)
    except Exception:
        logger.warning("The new model could not be loaded, going back to the old one")
        llm.load_model(old)
        raise
