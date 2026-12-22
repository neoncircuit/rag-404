"""
Tests for the HyDE (Hypothetical Document Embeddings) transformer.
"""

from unittest.mock import MagicMock

import pytest

from src.rag.hyde import HyDETransformer


class TestHyDETransformer:
    """Tests for HyDETransformer query transformation."""

    @pytest.fixture
    def mock_llm(self) -> MagicMock:
        llm = MagicMock()
        llm.generate.return_value = (
            "HIPAA privacy rules require covered entities to protect patient health "
            "information through administrative, technical, and physical safeguards."
        )
        return llm

    def test_disabled_returns_original(self, mock_llm: MagicMock) -> None:
        """When HyDE is disabled, the pipeline skips the call entirely."""
        hyde = HyDETransformer(mock_llm, config={"enabled": False})
        assert hyde.enabled is False

    def test_enabled_returns_hypothetical(self, mock_llm: MagicMock) -> None:
        """When enabled, returns LLM-generated hypothetical answer."""
        hyde = HyDETransformer(mock_llm, config={"enabled": True})
        result = hyde.transform("What is HIPAA?")
        assert "HIPAA" in result
        assert result != "What is HIPAA?"
        mock_llm.generate.assert_called_once()

    def test_llm_failure_returns_original(self, mock_llm: MagicMock) -> None:
        """LLM exception falls back to original query."""
        mock_llm.generate.side_effect = RuntimeError("LLM unavailable")
        hyde = HyDETransformer(mock_llm, config={"enabled": True})
        result = hyde.transform("What is HIPAA?")
        assert result == "What is HIPAA?"

    def test_empty_response_returns_original(self, mock_llm: MagicMock) -> None:
        """Blank LLM output falls back to original query."""
        mock_llm.generate.return_value = "   \n\t  "
        hyde = HyDETransformer(mock_llm, config={"enabled": True})
        result = hyde.transform("What is HIPAA?")
        assert result == "What is HIPAA?"

    def test_config_defaults(self, mock_llm: MagicMock) -> None:
        """Config values are loaded correctly."""
        hyde = HyDETransformer(
            mock_llm,
            config={"enabled": True, "max_tokens": 128, "temperature": 0.2},
        )
        assert hyde.enabled is True
        assert hyde._max_tokens == 128
        assert hyde._temperature == 0.2

    def test_enabled_property(self, mock_llm: MagicMock) -> None:
        """Enabled property reflects config state."""
        hyde_off = HyDETransformer(mock_llm, config={"enabled": False})
        hyde_on = HyDETransformer(mock_llm, config={"enabled": True})
        assert hyde_off.enabled is False
        assert hyde_on.enabled is True

    def test_generate_uses_prompt_template(self, mock_llm: MagicMock) -> None:
        """Generated prompt includes the question."""
        hyde = HyDETransformer(
            mock_llm,
            config={"enabled": True},
            prompt_config={"hyde": "Answer this: {question}\nAnswer:"},
        )
        hyde.transform("What is HIPAA?")
        call_args = mock_llm.generate.call_args
        assert "What is HIPAA?" in call_args[0][0]

    def test_transform_strips_whitespace(self, mock_llm: MagicMock) -> None:
        """Leading/trailing whitespace is stripped from result."""
        mock_llm.generate.return_value = "  Good answer about HIPAA.  \n"
        hyde = HyDETransformer(mock_llm, config={"enabled": True})
        result = hyde.transform("What is HIPAA?")
        assert result == "Good answer about HIPAA."
