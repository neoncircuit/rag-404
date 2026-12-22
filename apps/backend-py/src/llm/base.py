"""
Abstract base class for local LLM backends.
"""

from abc import ABC, abstractmethod
from collections.abc import Generator


class LocalLLMBase(ABC):
    """
    Abstract interface for local language model backends.

    Both OllamaClient and LlamaCppClient implement this interface,
    allowing the RAG pipeline to work with either backend.
    """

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
