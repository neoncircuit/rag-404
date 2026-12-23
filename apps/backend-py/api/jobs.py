"""
Allows one long job at a time and runs the short ones.
"""

import asyncio
import threading
from collections.abc import Callable
from typing import TypeVar

from fastapi.responses import JSONResponse, Response

from api.errors import error_body, error_response

T = TypeVar("T")


class JobLock:
    """
    Allows one long job at a time. Never waits.
    """

    def __init__(self) -> None:
        """
        Start with no job running.
        """
        self._lock = threading.Lock()

    @property
    def busy(self) -> bool:
        """
        Whether a job is running.
        """
        return self._lock.locked()

    def try_acquire(self) -> bool:
        """
        Claim the lock if it is free.

        Returns:
            True if the caller now holds it.
        """
        return self._lock.acquire(blocking=False)

    def release(self) -> None:
        """
        End the job. May be called from another thread than ``try_acquire()``.
        """
        self._lock.release()


def busy_reply() -> JSONResponse:
    """
    Build the reply for a job that cannot start.

    Returns:
        409 reply.
    """
    return JSONResponse(error_body("busy", "Another job is running."), status_code=409)


async def in_thread(work: Callable[[], T]) -> T:
    """
    Run work that must happen even if the request is cancelled, because it frees the lock.

    Without the shield, cancelling while all threads are taken would drop the work before it starts.

    Args:
        work: Function that releases the lock when it ends.

    Returns:
        Result of the work.
    """
    return await asyncio.shield(asyncio.to_thread(work))


async def run_job(lock: JobLock, work: Callable[[], Response]) -> Response:
    """
    Run one short job, or reply at once if another is running.

    Args:
        lock: Shared job lock.
        work: Does the job and builds the reply.

    Returns:
        Reply of the job, or an error reply.
    """
    if not lock.try_acquire():
        return busy_reply()

    def locked() -> Response:
        try:
            return work()
        finally:
            lock.release()

    try:
        return await in_thread(locked)
    except Exception as err:
        return error_response(err)
