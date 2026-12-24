"""
Retry wrapper for LLM judge backends that are rate limited or busy.
"""

import logging
import random
import time
from collections.abc import Callable

from src.eval.data_models import JudgeScore
from src.eval.judge_base import JudgeBase
from src.handlers import JudgeRateLimitError, JudgeUnavailableError

logger = logging.getLogger(__name__)


class RetryJudgeWrapper(JudgeBase):
    """
    Delegate judge calls and retry only when the service is rate limited or busy.

    Args:
        judge: The judge backend to wrap.
        max_attempts: Total calls allowed per prompt. 1 disables retry.
        base_delay_s: Delay before the first retry; doubles on each further retry.
        max_delay_s: Upper bound for any single delay.
        sleep: Sleep function, injectable for tests.
        jitter: Returns extra seconds added to each delay, injectable for tests.
    """

    def __init__(
        self,
        judge: JudgeBase,
        max_attempts: int = 5,
        base_delay_s: float = 2.0,
        max_delay_s: float = 60.0,
        sleep: Callable[[float], None] | None = None,
        jitter: Callable[[], float] | None = None,
    ) -> None:
        self._judge = judge
        self._max_attempts = max(1, int(max_attempts))
        self._base_delay_s = max(0.0, float(base_delay_s))
        self._max_delay_s = max(0.0, float(max_delay_s))
        self._sleep = sleep if sleep is not None else time.sleep
        self._jitter = jitter if jitter is not None else lambda: random.uniform(0.0, 1.0)

    @property
    def backend_name(self) -> str:
        """
        Human-readable name of the wrapped backend.

        Returns:
            Backend identifier string.
        """
        return self._judge.backend_name

    @property
    def model_name(self) -> str:
        """
        Name of the wrapped judge's model.

        Returns:
            Model name string.
        """
        return self._judge.model_name

    def health_check(self) -> bool:
        """
        Delegate the health check to the wrapped judge.

        Returns:
            True if the wrapped judge can accept scoring requests.
        """
        return self._judge.health_check()

    def score(self, prompt: str) -> JudgeScore:
        """
        Score through the wrapped judge, trying again when it is rate limited or busy.

        Args:
            prompt: Fully formatted judge prompt.

        Returns:
            JudgeScore from the first successful attempt.

        Raises:
            JudgeRateLimitError: If the last attempt is still rate limited.
            JudgeUnavailableError: If the service is still busy at the last attempt.
            JudgeBackendError: On any other backend failure, without retrying.
        """
        for attempt in range(1, self._max_attempts):
            try:
                return self._judge.score(prompt)
            except (JudgeRateLimitError, JudgeUnavailableError) as err:
                exponential = self._base_delay_s * 2 ** (attempt - 1)
                delay = min(exponential + self._jitter(), self._max_delay_s)
                logger.warning(f"{err} (attempt {attempt}/{self._max_attempts}); retrying in {delay:.1f}s")
                self._sleep(delay)
        return self._judge.score(prompt)
