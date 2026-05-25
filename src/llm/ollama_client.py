"""
Ollama backend client for local LLM inference.

Wraps the Ollama REST API (localhost:11434) for model management and text generation.
Ollama must be installed and running: https://ollama.ai
"""

from collections.abc import Generator

import ollama

from src.llm.base import LocalLLMBase
from src.handlers.error_handler import ModelLoadError, OllamaConnectionError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class OllamaClient(LocalLLMBase):
    """
    Local LLM client using Ollama as the backend.

    Ollama manages model downloads, quantization, and provides a simple
    API for inference. All data stays local on localhost:11434.
    """

    def __init__(self, host: str = "http://localhost:11434") -> None:
        """
        Initialize the Ollama client.

        Args:
            host: Ollama server URL.
        """
        self._host = host
        self._client = ollama.Client(host=host)
        self._model: str | None = None
        self._context_size: int = 4096

    def load_model(self, model_name_or_path: str, **kwargs) -> None:
        """
        Load (or verify) a model in Ollama.

        If the model is not downloaded yet, this will pull it.

        Args:
            model_name_or_path: Ollama model name (e.g., "mistral", "llama3", "phi").
            **kwargs: Additional options (e.g., context_size).
        """
        self._context_size = kwargs.get("context_size", 4096)

        try:
            # Check if model exists locally
            models = self.list_models()
            model_names = [m["name"] for m in models]

            # Match by base name (e.g., "mistral" matches "mistral:latest")
            found = any(
                model_name_or_path in name for name in model_names
            )

            if not found:
                logger.info(f"Model '{model_name_or_path}' not found locally, pulling...")
                self._client.pull(model_name_or_path)
                logger.info(f"Model '{model_name_or_path}' pulled successfully")

            self._model = model_name_or_path
            logger.info(f"Model loaded: {model_name_or_path}")

        except Exception as e:
            if "connection" in str(e).lower() or "refused" in str(e).lower():
                raise OllamaConnectionError(self._host, str(e))
            raise ModelLoadError(model_name_or_path, str(e))

    def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.9,
        stop: list[str] | None = None,
    ) -> str:
        """
        Generate text using Ollama.

        Args:
            prompt: Input text prompt.
            max_tokens: Maximum tokens to generate.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            stop: Stop sequences.

        Returns:
            Generated text.
        """
        self._ensure_model_loaded()

        options = {
            "num_predict": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }
        if stop:
            options["stop"] = stop

        response = self._client.generate(
            model=self._model,
            prompt=prompt,
            options=options,
            stream=False,
        )
        return response["response"]

    def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.9,
        stop: list[str] | None = None,
    ) -> Generator[str, None, None]:
        """
        Generate text with streaming output.

        Args:
            prompt: Input text prompt.
            max_tokens: Maximum tokens to generate.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            stop: Stop sequences.

        Yields:
            Text chunks as they arrive.
        """
        self._ensure_model_loaded()

        options = {
            "num_predict": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }
        if stop:
            options["stop"] = stop

        stream = self._client.generate(
            model=self._model,
            prompt=prompt,
            options=options,
            stream=True,
        )
        for chunk in stream:
            yield chunk["response"]

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count.

        Ollama doesn't expose a tokenize endpoint, so we use a heuristic.

        Args:
            text: Input text.

        Returns:
            Estimated token count.
        """
        # Rough heuristic: ~4 characters per token for English text
        return max(1, len(text) // 4)

    def unload_model(self) -> None:
        """
        Unload the current model reference.
        """
        self._model = None
        logger.info("Model unloaded")

    @property
    def context_size(self) -> int:
        """
        Return the configured context window size in tokens.

        Returns:
            Context size in tokens.
        """
        return self._context_size

    @property
    def model_loaded(self) -> bool:
        """
        Return whether a model is currently loaded.

        Returns:
            True if a model has been loaded, False otherwise.
        """
        return self._model is not None

    @property
    def model_name(self) -> str:
        """
        Return the name of the currently loaded model.

        Returns:
            Model name, or an empty string if no model is loaded.
        """
        return self._model or ""

    def list_models(self) -> list[dict]:
        """
        List all locally available Ollama models.

        Returns:
            List of dicts with model info (name, size, modified_at).
        """
        try:
            response = self._client.list()
            return [
                {
                    "name": m.model,
                    "size_bytes": m.size,
                    "size_gb": round(m.size / (1024**3), 2) if m.size else 0,
                    "modified_at": str(m.modified_at) if m.modified_at else "",
                }
                for m in response.models
            ]
        except Exception as e:
            if "connection" in str(e).lower() or "refused" in str(e).lower():
                raise OllamaConnectionError(self._host, str(e))
            raise

    def _ensure_model_loaded(self) -> None:
        """
        Raise an error if no model is loaded.
        """
        if not self.model_loaded:
            raise ModelLoadError("none", "No model loaded. Call load_model() first.")
