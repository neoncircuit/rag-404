"""
Runs one answer at a time in its own thread and passes it to the web server as events.
"""

import asyncio
import threading
from collections.abc import AsyncIterator, Callable

from fastapi.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from apps.backend.errors import describe_error
from apps.backend.events import describe_source, format_event
from src.rag.answer_stream import AnswerStream

CHECK_NOT_RUN = "The safety check did not run on this answer."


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


class AnswerResponse(StreamingResponse):
    """
    Streams one answer. The thread starts at once and stops when the response ends for any reason.
    """

    def __init__(self, stream: AnswerStream, lock: JobLock) -> None:
        """
        Start answering. Call from the event loop.

        Args:
            stream: Answer that has not started.
            lock: Lock held for this answer. The thread releases it.
        """
        self._stream = stream
        self._lock = lock
        self._loop = asyncio.get_running_loop()
        self._queue: asyncio.Queue[str | None] = asyncio.Queue()
        self._stop = threading.Event()
        super().__init__(self._events(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})
        threading.Thread(target=self._work, name="answer-stream", daemon=True).start()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Send the events. A disconnect ends this call early, even before the first event.

        Args:
            scope: Connection details.
            receive: Reads the request.
            send: Writes the response.
        """
        try:
            await super().__call__(scope, receive, send)
        finally:
            self._stop.set()

    async def _events(self) -> AsyncIterator[str]:
        """
        Yield events as the thread publishes them.
        """
        while (event := await self._queue.get()) is not None:
            yield event

    def _publish(self, event: str | None) -> None:
        """
        Pass an event from the thread to the web server.

        Args:
            event: Formatted event, or None at the end.
        """
        # The loop is closed if the server shut down during an answer
        if not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._queue.put_nowait, event)

    def _work(self) -> None:
        """
        Run the whole answer. MLflow needs it to start, run and close in one thread.
        """
        last_event = None
        try:
            last_event = _run_stream(self._stream, self._stop, self._publish)
        except Exception as err:
            _, code, message = describe_error(err)
            last_event = format_event("error", {"code": code, "message": message})
        finally:
            # Free the server before the last event, so the page can ask again straight away
            try:
                self._stream.close()
            finally:
                self._lock.release()
                self._publish(last_event)
                self._publish(None)


def _run_stream(stream: AnswerStream, stop: threading.Event, publish: Callable[[str], None]) -> str | None:
    """
    Read the whole answer, publishing sources and text.

    Args:
        stream: Answer to read.
        stop: Set when nobody is listening any more.
        publish: Sends one formatted event to the web server.

    Returns:
        The ``done`` event, or None if it was stopped.
    """
    sources_sent = False

    def publish_sources() -> None:
        sources = [describe_source(index, result) for index, result in enumerate(stream.sources, start=1)]
        publish(format_event("sources", {"sources": sources}))

    for text in stream:
        if stop.is_set():
            return None
        if not sources_sent:
            publish_sources()
            sources_sent = True
        publish(format_event("token", {"text": text}))
    if not sources_sent:
        publish_sources()

    # A check that did not run must never look like a passed one
    not_run = stream.validation_passed is None
    warnings = [*stream.validation_warnings, *([CHECK_NOT_RUN] if not_run else [])]
    return format_event(
        "done",
        {
            "refusal": stream.refusal,
            "validation": {"passed": stream.validation_passed is True, "warnings": warnings},
            "latency_ms": round(stream.latency_ms or 0),
        },
    )
