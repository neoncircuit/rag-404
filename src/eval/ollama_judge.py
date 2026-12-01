"""
Ollama-based LLM judge backend.

Uses the local Ollama REST API for judge scoring. All data stays
on the machine — no network calls leave localhost.
"""

import logging
import re

import ollama

from config import get_model_config
from src.eval.data_models import JudgeScore
from src.eval.judge_base import JudgeBase
from src.handlers import JudgeBackendError

logger = logging.getLogger(__name__)


class OllamaJudge(JudgeBase):
    """
    LLM-as-a-judge using a local Ollama model.

    Uses the Ollama REST API to generate judge scores. The model must
    already be available in the local Ollama instance (use ``ollama pull``).
    All data stays local — no network calls leave the machine.

    Args:
        config: Optional config dict override. Loaded from model_config if None.
    """

    def __init__(self, config: dict | None = None) -> None:
        model_cfg = get_model_config()
        eval_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {})
        judge_cfg = eval_cfg.get("judge", {})
        ollama_cfg = judge_cfg.get("ollama", {})
        # Merge shared settings (temperature, max_tokens) with backend-specific
        defaults = {k: v for k, v in judge_cfg.items() if k not in ("ollama", "gemini", "anthropic")}
        merged = {**defaults, **ollama_cfg}
        self._config = config or merged
        self._model = self._config.get("model", "mistral")
        self._host = self._config.get(
            "host",
            model_cfg.get("ollama", {}).get("host", "http://localhost:11434"),
        )
        self._temperature = self._config.get("temperature", 0.1)
        self._max_tokens = self._config.get("max_tokens", 128)
        self._client: ollama.Client | None = None

    def _get_client(self) -> ollama.Client:
        """
        Lazily initialize the Ollama client.

        Returns:
            Configured ollama.Client instance.
        """
        if self._client is None:
            self._client = ollama.Client(host=self._host)
        return self._client

    @property
    def backend_name(self) -> str:
        """
        Human-readable name of this judge backend.

        Returns:
            The string "ollama".
        """
        return "ollama"

    @property
    def model_name(self) -> str:
        """
        Name of the Ollama model used for judging.

        Returns:
            Model name string (e.g., "mistral").
        """
        return self._model

    def score(self, prompt: str) -> JudgeScore:
        """
        Send prompt to Ollama and parse the judge response.

        Args:
            prompt: Fully formatted judge prompt.

        Returns:
            JudgeScore with parsed numeric score and reasoning.

        Raises:
            JudgeBackendError: If the Ollama request fails.
        """
        try:
            client = self._get_client()
            response = client.generate(
                model=self._model,
                prompt=prompt,
                options={
                    "temperature": self._temperature,
                    "num_predict": self._max_tokens,
                },
            )
            raw = response.get("response", "").strip()
            return self._parse_score(raw)
        except Exception as e:
            raise JudgeBackendError("ollama", str(e)) from e

    def _parse_score(self, raw: str) -> JudgeScore:
        """
        Parse a judge response into a structured score.

        Expected format: ``N - One sentence reason``. Falls back to
        extracting the first digit 1-5 from the response.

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

    def health_check(self) -> bool:
        """
        Verify Ollama is reachable and the judge model is available.

        Model names may include an Ollama tag (e.g. ``qwen2.5:7b``). The check
        matches on the base name and, when a tag is supplied, requires the tag
        to match as well. A tagless requested name matches any tag for that
        model.

        Returns:
            True if the Ollama server is running and the model exists.
        """
        try:
            client = self._get_client()
            response = client.list()

            # The Ollama Python SDK may return either a dict or a ListResponse
            # object with a ``models`` attribute.
            if hasattr(response, "models"):
                model_list = response.models
            else:
                model_list = response.get("models", [])

            requested_base, _, requested_tag = self._model.partition(":")
            for m in model_list:
                if hasattr(m, "model"):
                    name = m.model
                elif isinstance(m, dict):
                    name = m.get("name", "")
                else:
                    name = ""
                listed_base, _, listed_tag = name.partition(":")
                if listed_base != requested_base:
                    continue
                if requested_tag and listed_tag != requested_tag:
                    continue
                return True
            return False
        except Exception:
            logger.warning("Ollama judge health check failed")
            return False
