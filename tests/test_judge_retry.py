"""Tests for judge retry wrapper."""

import logging
from unittest.mock import patch

import pytest

from src.eval.data_models import JudgeScore
from src.eval.judge_base import JudgeBase
from src.eval.judge_factory import create_judge
from src.eval.judge_retry import RetryJudgeWrapper
from src.handlers import JudgeBackendError, JudgeRateLimitError


class FakeJudge(JudgeBase):
    def __init__(self, outcomes: list[object]) -> None:
        self._outcomes = outcomes
        self.calls = 0

    @property
    def backend_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-model"

    def health_check(self) -> bool:
        return True

    def score(self, prompt: str) -> JudgeScore:
        self.calls += 1
        outcome = self._outcomes[min(self.calls - 1, len(self._outcomes) - 1)]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_fails_twice_then_succeeds() -> None:
    fake = FakeJudge(
        [JudgeRateLimitError("fake", "429"), JudgeRateLimitError("fake", "429"), JudgeScore(4.0, "ok", "4 - ok")]
    )
    delays: list[float] = []
    judge = RetryJudgeWrapper(
        fake, max_attempts=5, base_delay_s=1.0, max_delay_s=10.0, sleep=lambda delay: delays.append(delay)
    )
    assert judge.score("prompt").score == 4.0
    assert fake.calls == 3
    assert len(delays) == 2


def test_attempts_exhausted_reraises() -> None:
    error = JudgeRateLimitError("fake", "429")
    fake = FakeJudge([error])
    judge = RetryJudgeWrapper(fake, max_attempts=3, base_delay_s=0.1, max_delay_s=1.0, sleep=lambda _delay: None)
    with pytest.raises(JudgeRateLimitError) as exc:
        judge.score("prompt")
    assert exc.value is error
    assert fake.calls == 3


def test_non_rate_limit_error_not_retried() -> None:
    fake = FakeJudge([JudgeBackendError("fake", "bad")])
    judge = RetryJudgeWrapper(fake, max_attempts=5, base_delay_s=1.0, max_delay_s=10.0, sleep=lambda _delay: None)
    with pytest.raises(JudgeBackendError):
        judge.score("prompt")
    assert fake.calls == 1


def test_max_attempts_one_makes_one_call() -> None:
    fake = FakeJudge([JudgeRateLimitError("fake", "429")])
    delays: list[float] = []
    judge = RetryJudgeWrapper(
        fake, max_attempts=1, base_delay_s=1.0, max_delay_s=10.0, sleep=lambda delay: delays.append(delay)
    )
    with pytest.raises(JudgeRateLimitError):
        judge.score("prompt")
    assert fake.calls == 1
    assert delays == []


def test_delays_grow_and_are_capped() -> None:
    fake = FakeJudge([JudgeRateLimitError("fake", "429")])
    delays: list[float] = []
    judge = RetryJudgeWrapper(
        fake,
        max_attempts=6,
        base_delay_s=2.0,
        max_delay_s=5.0,
        jitter=lambda: 0.0,
        sleep=lambda delay: delays.append(delay),
    )
    with pytest.raises(JudgeRateLimitError):
        judge.score("prompt")
    assert delays == [2.0, 4.0, 5.0, 5.0, 5.0]


def test_delegates_metadata_and_health() -> None:
    fake = FakeJudge([JudgeScore(4.0, "ok", "4")])
    judge = RetryJudgeWrapper(fake, max_attempts=1, base_delay_s=1.0, max_delay_s=10.0, sleep=lambda _delay: None)
    assert judge.backend_name == "fake"
    assert judge.model_name == "fake-model"
    assert judge.health_check() is True


def test_each_retry_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    fake = FakeJudge([JudgeRateLimitError("fake", "429"), JudgeScore(4.0, "ok", "4")])
    judge = RetryJudgeWrapper(fake, max_attempts=3, base_delay_s=1.0, max_delay_s=10.0, sleep=lambda _delay: None)
    with caplog.at_level(logging.WARNING, logger="src.eval.judge_retry"):
        judge.score("prompt")
    assert len(caplog.records) == 1
    assert "attempt 1/3" in caplog.text


def test_factory_applies_retry_settings_from_config() -> None:
    fake = FakeJudge([JudgeRateLimitError("fake", "429")])
    retry = {"max_attempts": 2, "base_delay_s": 0.0, "max_delay_s": 0.0}
    config = {"advanced_rag": {"evaluation": {"judge": {"retry": retry}}}}
    with (
        patch("src.eval.judge_factory.get_model_config", return_value=config),
        patch("src.eval.ollama_judge.OllamaJudge", return_value=fake),
        pytest.raises(JudgeRateLimitError),
    ):
        create_judge("ollama").score("prompt")
    assert fake.calls == 2
