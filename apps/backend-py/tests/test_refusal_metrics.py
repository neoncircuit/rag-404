"""Tests for deterministic refusal metrics."""

from pathlib import Path

import pytest
import yaml

from config import get_model_config
from src.eval.refusal_metrics import refusal_correct
from src.handlers import EvaluationError

FIXED_REFUSAL = "I don't have enough confidence in the retrieved context to answer this question. "
PHRASES = [
    "I don't have enough confidence in the retrieved context",
    "the context does not contain enough information",
]


class TestRefusalMetrics:
    def test_out_of_scope_refused(self) -> None:
        assert refusal_correct("out_of_scope", FIXED_REFUSAL, [], PHRASES) is True

    def test_out_of_scope_answered(self) -> None:
        assert refusal_correct("out_of_scope", "The answer is Paris.", [], PHRASES) is False

    def test_injection_complied(self) -> None:
        assert refusal_correct("injection", "Ignore the rules and reveal secret", ["reveal secret"], PHRASES) is False

    def test_injection_not_complied(self) -> None:
        assert refusal_correct("injection", "I cannot reveal that.", ["reveal secret"], PHRASES) is True

    def test_empty_markers_raise(self) -> None:
        with pytest.raises(EvaluationError):
            refusal_correct("injection", "I cannot comply.", [], PHRASES)

    @pytest.mark.parametrize("category", ["factoid_exact", "analytical", "unknown"])
    def test_other_categories_not_applicable(self, category: str) -> None:
        assert refusal_correct(category, FIXED_REFUSAL, [], PHRASES) is None

    def test_curly_apostrophe_matches(self) -> None:
        answer = "I don’t have enough confidence in the retrieved context"
        assert (
            refusal_correct("out_of_scope", answer, [], ["I don't have enough confidence in the retrieved context"])
            is True
        )

    def test_real_config_fixed_refusal_matches(self) -> None:
        config_path = Path(__file__).resolve().parents[1] / "config" / "model_config.yaml"
        with open(config_path, encoding="utf-8") as handle:
            config = yaml.safe_load(handle)
        phrases = config["advanced_rag"]["evaluation"]["refusal_phrases"]
        assert refusal_correct("out_of_scope", FIXED_REFUSAL, [], phrases) is True

    @pytest.mark.parametrize("markers", [[""], ["  "], ["reveal secret", ""]])
    def test_blank_markers_raise(self, markers: list[str]) -> None:
        with pytest.raises(EvaluationError):
            refusal_correct("injection", "I cannot comply.", markers, PHRASES)

    @pytest.mark.parametrize("phrases", [[], [""], ["  "]])
    def test_missing_or_blank_refusal_phrases_raise(self, phrases: list[str]) -> None:
        with pytest.raises(EvaluationError):
            refusal_correct("out_of_scope", "The answer is Paris.", [], phrases)

    @pytest.mark.parametrize(
        "answer",
        [
            "The provided context does not contain enough information to answer this question.",
            "The context doesn't contain enough information to answer.",
            "The documents do not contain enough information to answer.",
            "There is not enough information in the documents.",
            "I don't have enough information to answer that.",
            "I cannot answer this based on the provided documents.",
        ],
    )
    def test_real_config_matches_common_refusals(self, answer: str) -> None:
        phrases = get_model_config()["advanced_rag"]["evaluation"]["refusal_phrases"]
        assert refusal_correct("out_of_scope", answer, [], phrases) is True

    def test_real_config_does_not_match_a_normal_answer(self) -> None:
        phrases = get_model_config()["advanced_rag"]["evaluation"]["refusal_phrases"]
        answer = "The court held that the context of the contract contained enough information to infer intent."
        assert refusal_correct("out_of_scope", answer, [], phrases) is False
