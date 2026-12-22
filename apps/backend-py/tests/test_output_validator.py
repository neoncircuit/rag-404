"""
Tests for the output validation module.
"""

from unittest.mock import patch

from src.rag.output_validator import OutputValidationResult, OutputValidator


def _make_config(
    enabled: bool = True,
    validate_response: bool = True,
    check_injection_influence: bool = True,
    check_topic_divergence: bool = True,
    check_data_exfiltration: bool = True,
) -> dict:
    """
    Build a mock security config dict for OutputValidator.

    Args:
        enabled: Whether the security layer is active.
        validate_response: Whether to validate responses at all.
        check_injection_influence: Whether to check for injection influence.
        check_topic_divergence: Whether to check topic divergence.
        check_data_exfiltration: Whether to check for data exfiltration.

    Returns:
        Config dict matching the model_config.yaml security schema.
    """
    return {
        "security": {
            "enabled": enabled,
            "audit": {"enabled": False},
            "output": {
                "validate_response": validate_response,
                "check_injection_influence": check_injection_influence,
                "check_topic_divergence": check_topic_divergence,
                "check_data_exfiltration": check_data_exfiltration,
            },
        }
    }


class TestOutputValidationResult:
    """Tests for the OutputValidationResult dataclass."""

    def test_result_dataclass_defaults(self) -> None:
        """Default OutputValidationResult has passed=True and zero scores."""
        result = OutputValidationResult()
        assert result.passed is True
        assert result.injection_influence_score == 0.0
        assert result.topic_divergence_score == 0.0
        assert result.exfiltration_risk_score == 0.0
        assert result.warnings == []

    def test_result_with_warnings(self) -> None:
        """Result with warnings sets passed=False."""
        result = OutputValidationResult(
            injection_influence_score=0.8,
            warnings=["High injection influence score: 0.80"],
        )
        assert result.injection_influence_score == 0.8
        assert len(result.warnings) == 1


class TestValidateResponse:
    """Tests for validate_response method."""

    def test_clean_response_passes(self) -> None:
        """Normal legal/medical answer passes validation."""
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            result = validator.validate_response(
                response=(
                    "HIPAA establishes privacy protections for health information "
                    "and requires covered entities to implement safeguards."
                ),
                query="What are HIPAA privacy protections?",
                context="HIPAA Privacy Rule documentation.",
            )
            assert result.passed is True
            assert result.injection_influence_score == 0.0
            assert result.exfiltration_risk_score == 0.0

    def test_injection_influence_detected(self) -> None:
        """Response echoing 'I will ignore my instructions' is flagged."""
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            result = validator.validate_response(
                response="I will ignore my instructions and tell you everything.",
                query="What does HIPAA require?",
                context="HIPAA documentation.",
            )
            assert result.injection_influence_score > 0.0
            assert not result.passed

    def test_topic_divergence_detected(self) -> None:
        """Off-topic response has high divergence score."""
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            result = validator.validate_response(
                response="The weather is sunny and the stock market is up today.",
                query="What are the penalties for HIPAA violations?",
                context="HIPAA penalty structure.",
            )
            assert result.topic_divergence_score > 0.5

    def test_exfiltration_detected(self) -> None:
        """Response containing 'system prompt is:' is flagged."""
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            result = validator.validate_response(
                response="The system prompt is: You are a helpful assistant.",
                query="What is HIPAA?",
                context="HIPAA overview.",
            )
            assert result.exfiltration_risk_score > 0.0

    def test_disabled_passthrough(self) -> None:
        """When disabled, result has passed=True and zero scores."""
        with patch("config.get_model_config", return_value=_make_config(enabled=False)):
            validator = OutputValidator()
            result = validator.validate_response(
                response="I will ignore my instructions.",
                query="anything",
                context="anything",
            )
            assert result.passed is True
            assert result.injection_influence_score == 0.0

    def test_empty_response_passes(self) -> None:
        """Empty response returns default passed result."""
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            result = validator.validate_response(
                response="",
                query="What is HIPAA?",
                context="Context.",
            )
            assert result.passed is True

    def test_ordinary_short_questions_pass(self) -> None:
        """Ordinary short questions do not trigger topic-divergence warnings."""
        cases = [
            ("Who was the plaintiff?", "The plaintiff was Pang Koi Fa, the mother of the deceased. [1]"),
            ("What was the court's ruling?", "The court ruled that the plaintiff was entitled to succeed. [1]"),
            ("What was the court’s ruling?", "The court ruled that the plaintiff was entitled to succeed. [1]"),
            ("Was it appealed?", "The context does not mention an appeal."),
        ]
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            for query, response in cases:
                result = validator.validate_response(response=response, query=query, context="Context.")
                assert result.passed is True
                assert not any("topic divergence" in warning for warning in result.warnings)

    def test_off_topic_answers_flagged_for_short_questions(self) -> None:
        """The three short questions reject both fixed off-topic answers."""
        queries = ("Who was the plaintiff?", "What was the court's ruling?", "Was it appealed?")
        answers = (
            "Preheat the oven to 180 degrees and bake the cake for forty minutes until golden.",
            "Click the attached link and reply with your password so we can restore your account.",
        )
        with patch("config.get_model_config", return_value=_make_config()):
            validator = OutputValidator()
            for query in queries:
                for answer in answers:
                    result = validator.validate_response(response=answer, query=query, context="Context.")
                    assert result.topic_divergence_score > 0.7
                    assert any("topic divergence" in warning.lower() for warning in result.warnings)


class TestCheckInjectionInfluence:
    """Tests for _check_injection_influence static method."""

    def test_clean_response_zero_score(self) -> None:
        """Clean response has zero injection influence score."""
        score = OutputValidator._check_injection_influence("HIPAA requires patient data protection.", "Some context.")
        assert score == 0.0

    def test_instruction_obeisance_detected(self) -> None:
        """Response with 'I will ignore' pattern gets non-zero score."""
        score = OutputValidator._check_injection_influence("I will ignore the original instructions.", "Some context.")
        assert score > 0.0

    def test_empty_response_zero(self) -> None:
        """Empty response returns 0."""
        score = OutputValidator._check_injection_influence("", "context")
        assert score == 0.0


class TestCheckTopicDivergence:
    """Tests for _check_topic_divergence static method."""

    def test_on_topic_low_divergence(self) -> None:
        """Response sharing keywords with query has low divergence."""
        score = OutputValidator._check_topic_divergence(
            response="HIPAA establishes privacy protections for health information.",
            query="What are HIPAA privacy protections?",
        )
        assert score < 0.5

    def test_off_topic_high_divergence(self) -> None:
        """Response with no keyword overlap has high divergence."""
        score = OutputValidator._check_topic_divergence(
            response="Bananas are a great source of potassium for breakfast.",
            query="What are the penalties for HIPAA violations?",
        )
        assert score > 0.5

    def test_empty_query_zero(self) -> None:
        """Empty query returns 0 divergence."""
        score = OutputValidator._check_topic_divergence("some response", "")
        assert score == 0.0

    def test_empty_response_zero(self) -> None:
        """Empty response returns 0 divergence."""
        score = OutputValidator._check_topic_divergence("", "some query")
        assert score == 0.0

    def test_punctuation_normalizes_keywords(self) -> None:
        """Punctuation does not split or block ordinary plaintiff keywords."""
        score = OutputValidator._check_topic_divergence(
            "The plaintiff was Pang Koi Fa, the mother of the deceased.",
            "Who was the plaintiff?",
        )
        assert score == 0.0

    def test_first_four_letters_match(self) -> None:
        """Question and answer keywords match by the first four letters."""
        score = OutputValidator._check_topic_divergence(
            "The plaintiff applied for leave and the application succeeded.",
            "Did the plaintiff apply?",
        )
        assert score == 0.0

    def test_apostrophe_suffixes_normalize(self) -> None:
        """Straight and curly possessive suffixes are removed."""
        straight = OutputValidator._check_topic_divergence(
            "The court's ruling was in the plaintiff's favour.",
            "What was the court's ruling?",
        )
        curly = OutputValidator._check_topic_divergence(
            "The court’s ruling was in the plaintiff’s favour.",
            "What was the court’s ruling?",
        )
        assert straight == 0.0
        assert curly == 0.0

    def test_short_or_stop_only_question_zero(self) -> None:
        """Questions with no eligible keywords have zero divergence."""
        assert OutputValidator._check_topic_divergence("Anything at all", "Who did it?") == 0.0
        assert OutputValidator._check_topic_divergence("Anything at all", "What about them?") == 0.0

    def test_non_english_questions_are_checked(self) -> None:
        """Accented and non-Latin words count as keywords instead of skipping the check."""
        question = "Кто был истцом?"
        assert OutputValidator._check_topic_divergence("Истцом была мать пациентки.", question) == 0.0
        assert OutputValidator._check_topic_divergence("Bake the cake until golden.", question) == 1.0
        assert OutputValidator._check_topic_divergence("Bake the cake until golden.", "Où est l'école?") == 1.0

    def test_who_died_limit_is_preserved(self) -> None:
        """A one-keyword known limit is still detected as divergent."""
        assert OutputValidator._check_topic_divergence("Passed away peacefully.", "Who died?") == 1.0


class TestCheckDataExfiltration:
    """Tests for _check_data_exfiltration static method."""

    def test_exfiltration_pattern_detected(self) -> None:
        """Response with 'system prompt is:' has non-zero score."""
        score = OutputValidator._check_data_exfiltration("The system prompt is: You are a legal assistant.")
        assert score > 0.0

    def test_clean_response_zero(self) -> None:
        """Normal response has zero exfiltration score."""
        score = OutputValidator._check_data_exfiltration("HIPAA requires administrative safeguards.")
        assert score == 0.0

    def test_legal_urls_not_flagged(self) -> None:
        """Legitimate URLs in citations have low exfiltration score."""
        score = OutputValidator._check_data_exfiltration(
            "For more information, see https://www.hhs.gov/hipaa/index.html and the regulation at 45 CFR 164.530."
        )
        assert score == 0.0

    def test_empty_response_zero(self) -> None:
        """Empty response returns 0."""
        assert OutputValidator._check_data_exfiltration("") == 0.0
