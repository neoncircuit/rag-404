"""
llama.cpp backend client for local LLM inference.

Wraps llama-cpp-python for direct GGUF model loading and inference.
No server process needed -- models are loaded directly into the Python process.
"""

import time
from collections.abc import Generator
from pathlib import Path

from config import resolve_path
from src.handlers.error_handler import GGUFValidationError, ModelLoadError
from src.llm.base import LocalLLMBase
from src.llm.usage import ModelCall
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LlamaCppClient(LocalLLMBase):
    """
    Local LLM client using llama-cpp-python for direct GGUF inference.

    Loads quantized GGUF models directly into memory. Provides full control
    over context size, GPU offloading, and generation parameters.
    """

    def __init__(
        self,
        n_ctx: int = 4096,
        n_gpu_layers: int = 0,
        n_threads: int | None = None,
        verbose: bool = False,
    ) -> None:
        """
        Initialize the llama.cpp client.

        Args:
            n_ctx: Context window size in tokens.
            n_gpu_layers: Number of layers to offload to GPU (0=CPU only, -1=all).
            n_threads: Number of CPU threads (None=auto-detect).
            verbose: Whether to print llama.cpp debug output.
        """
        self._n_ctx = n_ctx
        self._n_gpu_layers = n_gpu_layers
        self._n_threads = n_threads
        self._verbose = verbose
        self._model = None
        self._model_path: str = ""

    def load_model(self, model_name_or_path: str, **kwargs) -> None:
        """
        Load a GGUF model file.

        Args:
            model_name_or_path: Path to a .gguf model file.
            **kwargs: Additional llama.cpp options.
        """
        from llama_cpp import Llama

        model_path = resolve_path(model_name_or_path)
        if not model_path.exists():
            raise ModelLoadError(str(model_path), "File not found")
        if not model_path.suffix == ".gguf":
            raise GGUFValidationError(str(model_path), "File must have .gguf extension")

        # Validate GGUF magic bytes
        with open(model_path, "rb") as f:
            magic = f.read(4)
            if magic != b"GGUF":
                raise GGUFValidationError(str(model_path), f"Invalid magic bytes: {magic!r} (expected b'GGUF')")

        n_ctx = kwargs.get("n_ctx", self._n_ctx)
        n_gpu_layers = kwargs.get("n_gpu_layers", self._n_gpu_layers)
        n_threads = kwargs.get("n_threads", self._n_threads)

        try:
            self._model = Llama(
                model_path=str(model_path),
                n_ctx=n_ctx,
                n_gpu_layers=n_gpu_layers,
                n_threads=n_threads or 0,  # 0 = auto in llama.cpp
                verbose=self._verbose,
            )
            self._model_path = str(model_path)
            self._n_ctx = n_ctx
            logger.info(f"Model loaded: {model_path.name} (ctx={n_ctx}, gpu_layers={n_gpu_layers})")
        except Exception as e:
            raise ModelLoadError(str(model_path), str(e)) from e

    def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.9,
        stop: list[str] | None = None,
    ) -> str:
        """
        Generate text from a prompt.

        Args:
            prompt: Input text.
            max_tokens: Maximum tokens to generate.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            stop: Stop sequences.

        Returns:
            Generated text.
        """
        self._ensure_model_loaded()

        result = self._model(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stop=stop or [],
            echo=False,
        )
        if usage := result.get("usage"):
            self._calls = (*self._calls, ModelCall(usage["prompt_tokens"], usage["completion_tokens"]))
        return result["choices"][0]["text"]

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
            prompt: Input text.
            max_tokens: Maximum tokens to generate.
            temperature: Sampling temperature.
            top_p: Nucleus sampling threshold.
            stop: Stop sequences.

        Yields:
            Text chunks as tokens are generated.
        """
        self._ensure_model_loaded()

        stream = self._model(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            stop=stop or [],
            echo=False,
            stream=True,
        )
        parts: list[str] = []
        first = None
        for chunk in stream:
            first = first or time.perf_counter()
            text = chunk["choices"][0]["text"]
            if text:
                parts.append(text)
                yield text
        seconds = time.perf_counter() - first if first else None
        # A stream has no counts. A prompt that is too long raises an error here, so nothing is cut
        written = len(self._model.tokenize("".join(parts).encode("utf-8"), add_bos=False))
        self._calls = (*self._calls, ModelCall(self.count_tokens(prompt), written, seconds))

    def count_tokens(self, text: str) -> int:
        """
        Count tokens using the model's tokenizer.

        Args:
            text: Input text.

        Returns:
            Exact token count.
        """
        self._ensure_model_loaded()
        tokens = self._model.tokenize(text.encode("utf-8"))
        return len(tokens)

    def unload_model(self) -> None:
        """
        Unload the model to free memory.
        """
        if self._model is not None:
            del self._model
            self._model = None
            self._model_path = ""
            logger.info("Model unloaded, memory freed")

    @property
    def context_size(self) -> int:
        """
        Return the configured context window size in tokens.

        Returns:
            Context size in tokens.
        """
        return self._n_ctx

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
        Return the stem of the loaded model's filename.

        Returns:
            Model filename without extension, or an empty string if no model is loaded.
        """
        if self._model_path:
            return Path(self._model_path).stem
        return ""

    def get_model_info(self) -> dict:
        """
        Get metadata about the loaded model.

        Returns:
            Dict with model information.
        """
        self._ensure_model_loaded()
        return {
            "path": self._model_path,
            "name": self.model_name,
            "context_size": self._n_ctx,
            "n_gpu_layers": self._n_gpu_layers,
        }

    def _ensure_model_loaded(self) -> None:
        """
        Raise if no model is loaded.
        """
        if not self.model_loaded:
            raise ModelLoadError("none", "No model loaded. Call load_model() first.")
