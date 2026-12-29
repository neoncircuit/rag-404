"""
Abstract base class for local LLM backends.
"""

from abc import ABC, abstractmethod
from collections.abc import Generator

from src.llm.usage import ModelCall, TokenUsage, add_up


class LocalLLMBase(ABC):
    """
    Abstract interface for local language model backends.

    Both OllamaClient and LlamaCppClient implement this interface,
    allowing the RAG pipeline to work with either backend.
    """

    _calls: tuple[ModelCall, ...] = ()

    def start_usage(self) -> None:
        """
        Start counting for a new answer. A client counts one answer at a time.
        """
        self._calls = ()

    def usage(self) -> TokenUsage | None:
        """
        Add up the finished calls since ``start_usage()``.

        Returns:
            Token counts, or None if the model was not asked or did not say.
        """
        return add_up(self._calls, self._running_context_size()) if self._calls else None

    def _running_context_size(self) -> int | None:
        """
        Context size the model really runs with, or None if unknown.
        """
        return self.context_size

    @abstractmethod
    def load_model(self, model_name_or_path: str, **kwargs) -> None:
        """
        Load a model for inference.

        Args:
            model_name_or_path: Model identifier (Ollama name or GGUF file path).
            **kwargs: Backend-specific options.
        """

    @abstractmethod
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
            prompt: Input text prompt.
            max_tokens: Maximum tokens to generate.
            temperature: Sampling temperature (0.0 = deterministic, higher = more random).
            top_p: Nucleus sampling threshold.
            stop: List of stop sequences.

        Returns:
            Generated text string.
        """

    @abstractmethod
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
            stop: List of stop sequences.

        Yields:
            Text chunks as they are generated.
        """

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """
        Count the number of tokens in a text string.

        Args:
            text: Input text.

        Returns:
            Number of tokens.
        """

    @abstractmethod
    def unload_model(self) -> None:
        """
        Unload the current model to free memory.
        """

    @property
    @abstractmethod
    def context_size(self) -> int:
        """
        Maximum context window size in tokens.
        """

    @property
    @abstractmethod
    def model_loaded(self) -> bool:
        """
        Whether a model is currently loaded.
        """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """
        Name or identifier of the currently loaded model.
        """
