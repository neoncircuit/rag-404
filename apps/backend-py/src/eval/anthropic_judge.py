"""
Anthropic Claude-based LLM judge backend.

Uses the Anthropic API for judge scoring. Requires
ANTHROPIC_API_KEY environment variable and internet access.
"""

import logging
import os
import re

from config import get_model_config
from src.eval.data_models import JudgeScore
from src.eval.judge_base import JudgeBase
from src.handlers import JudgeBackendError, JudgeRateLimitError

logger = logging.getLogger(__name__)


def _parse_score(raw: str) -> JudgeScore:
    """
    Parse a judge response into a structured score.

    Shared parser used by cloud judge backends.

    Args:
        raw: Raw text response from the LLM.

    Returns:
        JudgeScore with extracted score and reasoning.
    """
    score = 0.0
    reasoning = raw

    match = re.match(r"([1-5])\s*[-–—:.]?\s*(.*)", raw.strip())
    if match:
        score = float(match.group(1))
        reasoning = match.group(2).strip() if match.group(2).strip() else raw
    else:
        digit_match = re.search(r"[1-5]", raw)
        if digit_match:
            score = float(digit_match.group())

    return JudgeScore(score=score, reasoning=reasoning, raw_response=raw)


class AnthropicJudge(JudgeBase):
    """
    LLM-as-a-judge using Anthropic Claude API.

    Requires ``ANTHROPIC_API_KEY`` environment variable and internet access.
    Provides a high-quality cloud judge for benchmarking local judges.

    Args:
        config: Optional config dict override. Loaded from model_config if None.
    """

    def __init__(self, config: dict | None = None) -> None:
        model_cfg = get_model_config()
        eval_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {})
        judge_cfg = eval_cfg.get("judge", {})
        anthropic_cfg = judge_cfg.get("anthropic", {})
        defaults = {k: v for k, v in judge_cfg.items() if k not in ("ollama", "gemini", "anthropic")}
        merged = {**defaults, **anthropic_cfg}
        self._config = config or merged
        self._model = self._config.get("model", "claude-sonnet-4-20250514")
        self._api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self._temperature = self._config.get("temperature", 0.1)
        self._max_tokens = self._config.get("max_tokens", 128)
        self._client = None

    def _get_client(self):
        """
        Lazily initialize the Anthropic client.

        Returns:
            Configured Anthropic instance, or None if unavailable.
        """
        if self._client is None:
            try:
                import anthropic

                self._client = anthropic.Anthropic(api_key=self._api_key)
            except ImportError:
                logger.warning("anthropic not installed. Install with: pip install anthropic")
                return None
            except Exception as e:
                logger.warning(f"Failed to initialize Anthropic client: {e}")
                return None
        return self._client

    @property
    def backend_name(self) -> str:
        """
        Human-readable name of this judge backend.

        Returns:
            The string "anthropic".
        """
        return "anthropic"

    @property
    def model_name(self) -> str:
        """
        Name of the Anthropic model used for judging.

        Returns:
            Model name string (e.g., "claude-sonnet-4-20250514").
        """
        return self._model

    def score(self, prompt: str) -> JudgeScore:
        """
        Send prompt to Claude and parse the judge response.

        Args:
            prompt: Fully formatted judge prompt.

        Returns:
            JudgeScore with parsed numeric score and reasoning.

        Raises:
            JudgeBackendError: If the Anthropic request fails.
        """
        client = self._get_client()
        if client is None:
            raise JudgeBackendError("anthropic", "Client not initialized")

        try:
            response = client.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.content[0].text.strip()
            return _parse_score(raw)
        except Exception as e:
            status_code = getattr(e, "status_code", None)
            if status_code == 429:
                raise JudgeRateLimitError("anthropic", str(e)) from e
            raise JudgeBackendError("anthropic", str(e)) from e

    def health_check(self) -> bool:
        """
        Verify API key is set and Anthropic is reachable.

        Returns:
            True if the API key is configured and client can be initialized.
        """
        if not self._api_key:
            return False
        return self._get_client() is not None
