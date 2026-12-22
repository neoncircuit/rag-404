"""
Google Gemini-based LLM judge backend.

Uses the Google Genai API (google-genai package) for judge scoring.
Supports two modes:
  - Vertex AI Express Mode (default): Routes through Vertex AI, uses GCP credits.
    Requires a Vertex AI express mode API key.
  - Gemini Developer API: Uses the free-tier Gemini API directly.
Set ``use_vertex_ai: true/false`` in the gemini config section to toggle.
Requires GOOGLE_API_KEY environment variable and internet access.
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


class GeminiJudge(JudgeBase):
    """
    LLM-as-a-judge using Google Gemini API.

    Requires ``GOOGLE_API_KEY`` environment variable and internet access.
    Not suitable for fully-offline evaluation, but useful for comparing
    local judge scores against a cloud baseline.

    Args:
        config: Optional config dict override. Loaded from model_config if None.
    """

    def __init__(self, config: dict | None = None) -> None:
        model_cfg = get_model_config()
        eval_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {})
        judge_cfg = eval_cfg.get("judge", {})
        gemini_cfg = judge_cfg.get("gemini", {})
        defaults = {k: v for k, v in judge_cfg.items() if k not in ("ollama", "gemini", "anthropic")}
        merged = {**defaults, **gemini_cfg}
        self._config = config or merged
        self._model = self._config.get("model", "gemini-2.5-flash")
        self._api_key = os.getenv("GOOGLE_API_KEY", "")
        self._temperature = self._config.get("temperature", 0.1)
        self._max_tokens = self._config.get("max_tokens", 256)
        self._use_vertex_ai = self._config.get("use_vertex_ai", True)
        self._location = self._config.get("location", "asia-southeast1")
        self._client = None

    def _get_client(self):
        """
        Lazily initialize the Gemini client.

        Uses Vertex AI Express Mode (``vertexai=True``) by default, which
        routes through Vertex AI and consumes GCP credits. Falls back to
        the Gemini Developer API when ``use_vertex_ai`` is set to ``False``
        in config.

        Returns:
            Configured genai.Client instance, or None if unavailable.
        """
        if self._client is None:
            try:
                from google import genai

                if self._use_vertex_ai:
                    from google.genai import types

                    base_url = f"https://{self._location}-aiplatform.googleapis.com"
                    self._client = genai.Client(
                        vertexai=True,
                        api_key=self._api_key,
                        http_options=types.HttpOptions(base_url=base_url),
                    )
                else:
                    self._client = genai.Client(api_key=self._api_key)
            except ImportError:
                logger.warning("google-genai not installed. Install with: pip install google-genai")
                return None
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini client: {e}")
                return None
        return self._client

    @property
    def backend_name(self) -> str:
        """
        Human-readable name of this judge backend.

        Returns:
            The string "gemini".
        """
        return "gemini"

    @property
    def model_name(self) -> str:
        """
        Name of the Gemini model used for judging.

        Returns:
            Model name string (e.g., "gemini-2.0-flash").
        """
        return self._model

    def score(self, prompt: str) -> JudgeScore:
        """
        Send prompt to Gemini and parse the judge response.

        Args:
            prompt: Fully formatted judge prompt.

        Returns:
            JudgeScore with parsed numeric score and reasoning.

        Raises:
            JudgeBackendError: If the Gemini request fails.
        """
        client = self._get_client()
        if client is None:
            raise JudgeBackendError("gemini", "Client not initialized")

        try:
            from google.genai import types

            response = client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=self._temperature,
                    max_output_tokens=self._max_tokens,
                ),
            )
            raw = response.text.strip()
            return _parse_score(raw)
        except Exception as e:
            code = getattr(e, "code", None)
            if code == 429:
                raise JudgeRateLimitError("gemini", str(e)) from e
            raise JudgeBackendError("gemini", str(e)) from e

    def health_check(self) -> bool:
        """
        Verify API key is set and Gemini is reachable.

        Returns:
            True if the API key is configured and client can be initialized.
        """
        if not self._api_key:
            return False
        return self._get_client() is not None
