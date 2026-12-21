"""
Tests for judge backends and factory.

Uses mocks for all external SDK clients (ollama, google, anthropic).
No network calls or live services required.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest

from src.eval.judge_base import JudgeBase
from src.eval.judge_factory import create_judge
from src.eval.ollama_judge import OllamaJudge
from src.handlers import JudgeBackendError, JudgeRateLimitError

if TYPE_CHECKING:
    from src.eval.anthropic_judge import AnthropicJudge
    from src.eval.gemini_judge import GeminiJudge


# ---------------------------------------------------------------------------
# Score parsing tests (shared logic)
# ---------------------------------------------------------------------------


class TestScoreParsing:
    """Tests for the _parse_score method via OllamaJudge."""

    @pytest.fixture
    def judge(self) -> OllamaJudge:
        """Create an OllamaJudge with mock config."""
        from src.eval.ollama_judge import OllamaJudge

        return OllamaJudge(config={"model": "test-model", "host": "http://localhost:11434"})

    def test_standard_format(self, judge: OllamaJudge) -> None:
        """Standard 'N - reason' format."""
        result = judge._parse_score("4 - One claim not found in context")
        assert result.score == 4.0
        assert "One claim" in result.reasoning

    def test_colon_format(self, judge: OllamaJudge) -> None:
        """Alternative 'N: reason' format."""
        result = judge._parse_score("5: All claims supported")
        assert result.score == 5.0
        assert "All claims" in result.reasoning

    def test_digit_only(self, judge: OllamaJudge) -> None:
        """Response is just a number."""
        result = judge._parse_score("3")
        assert result.score == 3.0

    def test_embedded_digit(self, judge: OllamaJudge) -> None:
        """Number embedded in prose."""
        result = judge._parse_score("I would rate this a 4 out of 5 because most claims are supported.")
        assert result.score == 4.0
        assert result.raw_response == "I would rate this a 4 out of 5 because most claims are supported."

    def test_no_digit(self, judge: OllamaJudge) -> None:
        """No valid score digit found."""
        result = judge._parse_score("The answer is good.")
        assert result.score == 0.0

    def test_empty_response(self, judge: OllamaJudge) -> None:
        """Empty string response."""
        result = judge._parse_score("")
        assert result.score == 0.0

    def test_preserves_raw(self, judge: OllamaJudge) -> None:
        """Raw response is always preserved."""
        raw = "2 - Several claims are unsupported by the context"
        result = judge._parse_score(raw)
        assert result.raw_response == raw


# ---------------------------------------------------------------------------
# OllamaJudge tests
# ---------------------------------------------------------------------------


class TestOllamaJudge:
    """Tests for the Ollama judge backend."""

    @pytest.fixture
    def judge(self) -> OllamaJudge:
        """Create an OllamaJudge with mock config."""
        from src.eval.ollama_judge import OllamaJudge

        return OllamaJudge(config={"model": "mistral", "host": "http://localhost:11434"})

    def test_backend_name(self, judge: OllamaJudge) -> None:
        """Backend name is 'ollama'."""
        assert judge.backend_name == "ollama"

    def test_model_name(self, judge: OllamaJudge) -> None:
        """Model name matches config."""
        assert judge.model_name == "mistral"

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_score_success(self, mock_client_cls: MagicMock, judge: OllamaJudge) -> None:
        """Successful score returns JudgeScore."""
        mock_client = MagicMock()
        mock_client.generate.return_value = {"response": "4 - Most claims supported"}
        mock_client_cls.return_value = mock_client

        result = judge.score("Test prompt")
        assert result.score == 4.0
        assert "Most claims" in result.reasoning

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_score_failure_raises(self, mock_client_cls: MagicMock, judge: OllamaJudge) -> None:
        """Failed API call raises JudgeBackendError."""
        mock_client = MagicMock()
        mock_client.generate.side_effect = Exception("Connection refused")
        mock_client_cls.return_value = mock_client

        with pytest.raises(JudgeBackendError) as exc_info:
            judge.score("Test prompt")
        assert "ollama" in str(exc_info.value)

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_health_check_available(self, mock_client_cls: MagicMock, judge: OllamaJudge) -> None:
        """Health check returns True when model is available."""
        mock_client = MagicMock()
        mock_client.list.return_value = {"models": [{"name": "mistral:latest"}]}
        mock_client_cls.return_value = mock_client

        assert judge.health_check() is True

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_health_check_unavailable(self, mock_client_cls: MagicMock, judge: OllamaJudge) -> None:
        """Health check returns False when model is not available."""
        mock_client = MagicMock()
        mock_client.list.return_value = {"models": [{"name": "other:latest"}]}
        mock_client_cls.return_value = mock_client

        assert judge.health_check() is False

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_health_check_tagged_model(self, mock_client_cls: MagicMock) -> None:
        """Health check matches tagged model names like qwen2.5:7b."""
        from src.eval.ollama_judge import OllamaJudge

        judge = OllamaJudge(config={"model": "qwen2.5:7b", "host": "http://localhost:11434"})
        mock_client = MagicMock()
        mock_client.list.return_value = {"models": [{"name": "qwen2.5:7b"}]}
        mock_client_cls.return_value = mock_client

        assert judge.health_check() is True

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_health_check_tag_mismatch(self, mock_client_cls: MagicMock) -> None:
        """Health check returns False when the tag does not match."""
        from src.eval.ollama_judge import OllamaJudge

        judge = OllamaJudge(config={"model": "qwen2.5:7b", "host": "http://localhost:11434"})
        mock_client = MagicMock()
        mock_client.list.return_value = {"models": [{"name": "qwen2.5:14b"}]}
        mock_client_cls.return_value = mock_client

        assert judge.health_check() is False

    @patch("src.eval.ollama_judge.ollama.Client")
    def test_health_check_object_response(self, mock_client_cls: MagicMock) -> None:
        """Health check handles ListResponse-style objects from the Ollama SDK."""
        from src.eval.ollama_judge import OllamaJudge

        judge = OllamaJudge(config={"model": "qwen2.5:7b", "host": "http://localhost:11434"})
        mock_client = MagicMock()
        model_obj = MagicMock()
        model_obj.model = "qwen2.5:7b"
        response_obj = MagicMock()
        response_obj.models = [model_obj]
        mock_client.list.return_value = response_obj
        mock_client_cls.return_value = mock_client

        assert judge.health_check() is True


# ---------------------------------------------------------------------------
# GeminiJudge tests
# ---------------------------------------------------------------------------


class TestGeminiJudge:
    """Tests for the Gemini judge backend."""

    @pytest.fixture
    def judge(self) -> GeminiJudge:
        """Create a GeminiJudge with mock config and API key."""
        from src.eval.gemini_judge import GeminiJudge

        with patch.dict("os.environ", {"GOOGLE_API_KEY": "test-key"}):
            return GeminiJudge(config={"model": "gemini-2.0-flash"})

    def test_backend_name(self, judge: GeminiJudge) -> None:
        """Backend name is 'gemini'."""
        assert judge.backend_name == "gemini"

    def test_model_name(self, judge: GeminiJudge) -> None:
        """Model name matches config."""
        assert judge.model_name == "gemini-2.0-flash"

    def test_health_check_no_key(self) -> None:
        """Health check returns False without API key."""
        from src.eval.gemini_judge import GeminiJudge

        with patch.dict("os.environ", {}, clear=True):
            judge = GeminiJudge(config={"model": "gemini-2.0-flash"})
            assert judge.health_check() is False

    def test_fake_429_maps_to_rate_limit_error(self) -> None:
        from src.eval.gemini_judge import GeminiJudge

        judge = GeminiJudge(config={"model": "gemini-test"})
        judge._api_key = "test-key"
        fake_error = type("FakeGeminiError", (Exception,), {})
        fake_error.code = 429
        fake_error_instance = fake_error("rate limited")
        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = fake_error_instance
        judge._client = fake_client

        with patch.dict("sys.modules", {"google.genai.types": MagicMock()}), pytest.raises(JudgeRateLimitError):
            judge.score("Test prompt")

    def test_fake_non_429_maps_to_backend_error(self) -> None:
        from src.eval.gemini_judge import GeminiJudge

        judge = GeminiJudge(config={"model": "gemini-test"})
        judge._api_key = "test-key"
        fake_error = type("FakeGeminiError", (Exception,), {})
        fake_error.code = 500
        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = fake_error("server error")
        judge._client = fake_client

        with patch.dict("sys.modules", {"google.genai.types": MagicMock()}):
            with pytest.raises(JudgeBackendError) as exc:
                judge.score("Test prompt")
            assert not isinstance(exc.value, JudgeRateLimitError)

    def test_score_no_client_raises(self) -> None:
        """Score raises JudgeBackendError when client can't initialize."""
        from src.eval.gemini_judge import GeminiJudge

        with patch.dict("os.environ", {}, clear=True):
            judge = GeminiJudge(config={"model": "gemini-2.0-flash"})
            with pytest.raises(JudgeBackendError) as exc_info:
                judge.score("Test prompt")
            assert "gemini" in str(exc_info.value)


# ---------------------------------------------------------------------------
# AnthropicJudge tests
# ---------------------------------------------------------------------------


class TestAnthropicJudge:
    """Tests for the Anthropic judge backend."""

    @pytest.fixture
    def judge(self) -> AnthropicJudge:
        """Create an AnthropicJudge with mock config and API key."""
        from src.eval.anthropic_judge import AnthropicJudge

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            return AnthropicJudge(config={"model": "claude-sonnet-4-20250514"})

    def test_backend_name(self, judge: AnthropicJudge) -> None:
        """Backend name is 'anthropic'."""
        assert judge.backend_name == "anthropic"

    def test_model_name(self, judge: AnthropicJudge) -> None:
        """Model name matches config."""
        assert judge.model_name == "claude-sonnet-4-20250514"

    def test_health_check_no_key(self) -> None:
        """Health check returns False without API key."""
        from src.eval.anthropic_judge import AnthropicJudge

        with patch.dict("os.environ", {}, clear=True):
            judge = AnthropicJudge(config={"model": "claude-sonnet-4-20250514"})
            assert judge.health_check() is False

    def test_fake_429_maps_to_rate_limit_error(self) -> None:
        from src.eval.anthropic_judge import AnthropicJudge

        judge = AnthropicJudge(config={"model": "claude-test"})
        judge._api_key = "test-key"
        fake_error = type("FakeAnthropicError", (Exception,), {})
        fake_error.status_code = 429
        fake_client = MagicMock()
        fake_client.messages.create.side_effect = fake_error("rate limited")
        judge._client = fake_client

        with pytest.raises(JudgeRateLimitError):
            judge.score("Test prompt")

    def test_fake_non_429_maps_to_backend_error(self) -> None:
        from src.eval.anthropic_judge import AnthropicJudge

        judge = AnthropicJudge(config={"model": "claude-test"})
        judge._api_key = "test-key"
        fake_error = type("FakeAnthropicError", (Exception,), {})
        fake_error.status_code = 500
        fake_client = MagicMock()
        fake_client.messages.create.side_effect = fake_error("server error")
        judge._client = fake_client

        with pytest.raises(JudgeBackendError) as exc:
            judge.score("Test prompt")
        assert not isinstance(exc.value, JudgeRateLimitError)

    def test_score_no_client_raises(self) -> None:
        """Score raises JudgeBackendError when client can't initialize."""
        from src.eval.anthropic_judge import AnthropicJudge

        with patch.dict("os.environ", {}, clear=True):
            judge = AnthropicJudge(config={"model": "claude-sonnet-4-20250514"})
            with pytest.raises(JudgeBackendError) as exc_info:
                judge.score("Test prompt")
            assert "anthropic" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Factory tests
# ---------------------------------------------------------------------------


class TestCreateJudge:
    """Tests for the judge factory function."""

    def test_creates_ollama(self) -> None:
        """Factory creates OllamaJudge for 'ollama' backend."""
        judge = create_judge("ollama", config={"model": "test"})
        assert judge.backend_name == "ollama"

    def test_creates_gemini(self) -> None:
        """Factory creates GeminiJudge for 'gemini' backend."""
        with patch.dict("os.environ", {"GOOGLE_API_KEY": "test"}):
            judge = create_judge("gemini", config={"model": "test"})
            assert judge.backend_name == "gemini"

    def test_creates_anthropic(self) -> None:
        """Factory creates AnthropicJudge for 'anthropic' backend."""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test"}):
            judge = create_judge("anthropic", config={"model": "test"})
            assert judge.backend_name == "anthropic"

    def test_unknown_backend_raises(self) -> None:
        """Factory raises ValueError for unknown backend."""
        with pytest.raises(ValueError, match="Unknown judge backend"):
            create_judge("openai")

    @patch("src.eval.judge_factory.get_model_config")
    def test_default_reads_config(self, mock_config: MagicMock) -> None:
        """Factory reads backend from config when none specified."""
        mock_config.return_value = {"advanced_rag": {"evaluation": {"judge": {"backend": "ollama", "model": "test"}}}}
        judge = create_judge()
        assert judge.backend_name == "ollama"

    def test_returns_judge_base(self) -> None:
        """Factory returns a JudgeBase instance."""
        judge = create_judge("ollama", config={"model": "test"})
        assert isinstance(judge, JudgeBase)
