"""
Abstract base class for LLM-as-a-judge backends.

Defines the interface that all judge implementations must follow.
Separate from LocalLLMBase because judges do not manage model lifecycle.
"""

from abc import ABC, abstractmethod

from src.eval.data_models import JudgeScore


class JudgeBase(ABC):
    """
    Abstract interface for LLM-as-a-judge backends.

    Judge backends receive a formatted evaluation prompt and return
    a structured JudgeScore. Unlike LocalLLMBase, judges do not manage
    model lifecycle — they are either stateless (cloud APIs) or delegate
    model management to the underlying client (Ollama).
    """

    @abstractmethod
    def score(self, prompt: str) -> JudgeScore:
        """
        Score a formatted evaluation prompt.

        Args:
            prompt: Fully formatted judge prompt with context, answer, criteria.

        Returns:
            JudgeScore with numeric score, reasoning, and raw response.
        """

    @abstractmethod
    def health_check(self) -> bool:
        """
        Verify the backend is reachable and operational.

        Returns:
            True if the backend can accept scoring requests.
        """

    @property
    @abstractmethod
    def backend_name(self) -> str:
        """
        Human-readable name of this judge backend.

        Returns:
            Backend identifier string (e.g., "ollama", "gemini", "anthropic").
        """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """
        Name of the model used for judging.

        Returns:
            Model name or identifier string.
        """
