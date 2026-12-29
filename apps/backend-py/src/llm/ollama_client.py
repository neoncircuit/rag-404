"""
Ollama backend client for local LLM inference.

Wraps the Ollama REST API (localhost:11434) for model management and text generation.
Ollama must be installed and running: https://ollama.ai
"""

from collections.abc import Generator

import ollama

from src.handlers.error_handler import ModelLoadError, OllamaConnectionError
from src.llm.base import LocalLLMBase
from src.llm.usage import ModelCall
from src.utils.logger import get_logger

logger = get_logger(__name__)

# A cloud model is only a small file that points to an outside server
_SMALLEST_LOCAL_BYTES = 10 * 1024 * 1024

# Ollama halves a prompt that is too long, and counts only the rest. Text that fitted had 4.2 to 5.0 bytes per token
_MOST_BYTES_PER_TOKEN = 6.5


def is_cloud_model(name: str, size: int | None = None) -> bool:
    """
    Recognize models that Ollama runs on its own servers, such as ``gpt-oss:120b-cloud``.

    Args:
        name: Model name.
        size: Size on disk in bytes, which also reveals a copy under another name.

    Returns:
        True if using the model would send text to an outside server.
    """
    return name.lower().endswith(("-cloud", ":cloud")) or (size is not None and size < _SMALLEST_LOCAL_BYTES)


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
        if is_cloud_model(model_name_or_path):
            raise ModelLoadError(model_name_or_path, "cloud models are not allowed")

        try:
            # Check if model exists locally
            models = self.list_models()
            model_names = [m["name"] for m in models]

            # Match by base name (e.g., "mistral" matches "mistral:latest")
            found = any(model_name_or_path in name for name in model_names)

            if not found:
                logger.info(f"Model '{model_name_or_path}' not found locally, pulling...")
                self._client.pull(model_name_or_path)
                logger.info(f"Model '{model_name_or_path}' pulled successfully")

            self._model = model_name_or_path
            logger.info(f"Model loaded: {model_name_or_path}")

        except Exception as e:
            if "connection" in str(e).lower() or "refused" in str(e).lower():
                raise OllamaConnectionError(self._host, str(e)) from e
            raise ModelLoadError(model_name_or_path, str(e)) from e

    def keep_loaded(self, minutes: int) -> None:
        """
        Load the model into memory and keep it there, also after later questions.

        Args:
            minutes: Time without a question after which Ollama may unload it.
        """
        self._ensure_model_loaded()
        self._client.generate(model=self._model, prompt="", keep_alive=f"{minutes}m")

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
        self._count(prompt, response)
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
        chunk = None
        for chunk in stream:
            yield chunk["response"]
        self._count(prompt, chunk)

    def _count(self, prompt: str, reply: ollama.GenerateResponse | None) -> None:
        """
        Remember the token counts, which Ollama sends with the end of a reply.
        """
        read, written = (reply.get("prompt_eval_count"), reply.get("eval_count")) if reply else (None, None)
        if not read or written is None:
            return
        seconds = (reply.get("eval_duration") or 0) / 1e9
        cut = len(prompt.encode()) > read * _MOST_BYTES_PER_TOKEN
        self._calls = (*self._calls, ModelCall(read, written, seconds, cut))

    def _running_context_size(self) -> int | None:
        """
        Ask Ollama, because it picks the size itself, by the memory of the computer.
        """
        try:
            running = self._client.ps().models
        except Exception as err:
            logger.warning("Ollama did not report the context size: %s", err)
            return None
        names = (self._model, f"{self._model}:latest")
        return next((getattr(item, "context_length", None) for item in running if item.model in names), None)

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count.

        Ollama doesn't expose a tokenize endpoint, so we use a heuristic.

        Args:
            text: Input text.

        Returns:
            Estimated token count.
        """
        # About 4 bytes per token in English and in other scripts, but a token for every digit
        digits = sum(map(str.isdigit, text))
        return max(1, digits + (len(text.encode()) - digits) // 4)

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
        List the models that run on this computer. Cloud models are left out.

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
                if not is_cloud_model(m.model, m.size)
            ]
        except Exception as e:
            if "connection" in str(e).lower() or "refused" in str(e).lower():
                raise OllamaConnectionError(self._host, str(e)) from e
            raise

    def can_generate(self, name: str) -> bool:
        """
        Check whether a model writes text. Embedding models do not.

        Args:
            name: Installed model.

        Returns:
            True if it can, or if this Ollama version does not say.
        """
        capabilities = self._client.show(name).capabilities
        return capabilities is None or "completion" in capabilities

    def _ensure_model_loaded(self) -> None:
        """
        Raise an error if no model is loaded.
        """
        if not self.model_loaded:
            raise ModelLoadError("none", "No model loaded. Call load_model() first.")
