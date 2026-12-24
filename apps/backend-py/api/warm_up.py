"""
Loads the models when the server starts.
"""

import threading
from collections.abc import Callable

from src.handlers.error_handler import OllamaConnectionError
from src.utils.logger import get_logger

logger = get_logger(__name__)

RETRY_SECONDS = 5


def build_early(build: Callable[[], object], stopped: threading.Event | None) -> None:
    """
    Build the pipeline ahead of the first question, waiting for an Ollama that is not running yet.

    Other failures are only logged, because waiting does not repair them. The first question tries again.

    Args:
        build: Builds the pipeline.
        stopped: Set when the server stops. Without it there is only one try.
    """
    is_waiting = False
    while True:
        try:
            build()
            return
        except Exception as err:
            if stopped is None or not isinstance(err, OllamaConnectionError):
                logger.warning("Warm-up failed, will retry on the first question: %s", err)
                return
            if not is_waiting:
                logger.warning("Ollama does not answer, waiting for it: %s", err)
            is_waiting = True
        if stopped.wait(RETRY_SECONDS):
            return
