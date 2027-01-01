"""Per-call result of a streamed RAG answer."""

from __future__ import annotations

import time
from collections.abc import Callable, Generator, Iterator
from typing import NamedTuple

from src.llm.base import LocalLLMBase
from src.llm.usage import TokenUsage
from src.rag.retriever import RetrievalResult


class Progress(NamedTuple):
    """
    Position in the work before the text starts. ``stage`` is ``"read"`` or ``"combine"``.
    """

    stage: str
    step: int
    steps: int


class AnswerStream(Iterator[str]):
    """
    Iterator of answer text that also holds the results of its own query.

    Nothing runs until the first chunk is read. Each call to
    ``RAGPipeline.query_stream()`` returns a new instance, so two streams never
    share state. The ``set_*`` methods are for the pipeline only.
    """

    def __init__(
        self, start: Callable[[AnswerStream], Generator[str, None, None]], llm: LocalLLMBase | None = None
    ) -> None:
        """
        Prepare a stream without starting it.

        Args:
            start: Creates the text generator. Receives this object so it can record results.
            llm: Model that answers, to count its tokens. It counts one answer at a time.
        """
        # Calling a generator function runs none of its body, so this stays lazy.
        self._generator = start(self)
        self._sources: list[RetrievalResult] = []
        self._refusal: str | None = None
        self._validation_passed: bool | None = None
        self._validation_warnings: list[str] = []
        self._latency_ms: float | None = None
        self._progress: Progress | None = None
        self._llm = llm
        self._usage: TokenUsage | None = None
        self._started = False
        self._model: str | None = None

    @property
    def sources(self) -> list[RetrievalResult]:
        """
        Copy of the chunks used as context. Set before the first chunk of text is returned.
        """
        return list(self._sources)

    @property
    def refusal(self) -> str | None:
        """
        ``"low_confidence"`` if no chunk passed the confidence threshold, ``"blocked_question"``
        if the question guard refused, otherwise None.
        """
        return self._refusal

    @property
    def validation_passed(self) -> bool | None:
        """
        Layer 4 result, or None if the check has not run (still streaming, closed or failed).
        """
        return self._validation_passed

    @property
    def validation_warnings(self) -> list[str]:
        """
        Copy of the Layer 4 warnings.
        """
        return list(self._validation_warnings)

    @property
    def latency_ms(self) -> float | None:
        """
        Total time in milliseconds, or None until the stream finishes.
        """
        return self._latency_ms

    @property
    def progress(self) -> Progress | None:
        """
        Latest progress of a summary, or None if there is none to report.
        """
        return self._progress

    @property
    def usage(self) -> TokenUsage | None:
        """
        Tokens of all model calls, or None until the stream finishes or if the model was not asked.
        """
        return self._usage

    @property
    def model(self) -> str | None:
        """
        Name of the model that writes the text. None before the start, and for a refusal, which no model wrote.
        """
        return None if self._refusal else self._model

    def set_progress(self, stage: str, step: int, steps: int) -> None:
        """
        Record progress before the text starts.

        Args:
            stage: ``"read"`` or ``"combine"``.
            step: Current step, starting at 1.
            steps: Number of steps in this stage.
        """
        self._progress = Progress(stage, step, steps)

    def set_sources(self, sources: list[RetrievalResult]) -> None:
        """
        Record the chunks used as context.

        Args:
            sources: Retrieved chunks after filtering.
        """
        self._sources = list(sources)

    def announce(self, sources: list[RetrievalResult]) -> Generator[str, None, None]:
        """
        Record the chunks and hand over an empty text, so the reader knows them before the model starts to write.

        Args:
            sources: Retrieved chunks after filtering.
        """
        self.set_sources(sources)
        yield ""

    def set_refusal(self, refusal: str) -> None:
        """
        Record that the pipeline refused to answer.

        Args:
            refusal: Reason code, such as ``"low_confidence"``.
        """
        self._refusal = refusal

    def refuse(self, reason: str, text: str, start: float) -> Generator[str, None, None]:
        """
        Yield a refusal instead of an answer, and record it as finished.

        Args:
            reason: Reason code, see ``refusal``.
            text: Message to the user.
            start: ``time.perf_counter()`` value from the start of the query.
        """
        self.set_refusal(reason)
        self.set_validation(True, [])
        yield text
        self.set_latency((time.perf_counter() - start) * 1000)

    def set_validation(self, passed: bool, warnings: list[str]) -> None:
        """
        Record the Layer 4 result.

        Args:
            passed: Whether every check passed.
            warnings: Messages for the failed checks.
        """
        self._validation_passed = passed
        self._validation_warnings = list(warnings)

    def set_latency(self, latency_ms: float) -> None:
        """
        Record the total time.

        Args:
            latency_ms: Time from the first read to the end, in milliseconds.
        """
        self._latency_ms = latency_ms

    def __next__(self) -> str:
        """
        Return the next chunk of text, starting the query on the first call.

        Returns:
            Next chunk of answer text.
        """
        if not self._started and self._llm:
            self._llm.start_usage()
            self._model = self._llm.model_name  # Another one may be chosen later
        self._started = True
        try:
            return next(self._generator)
        except StopIteration:
            if self._llm and not self._usage:
                self._usage = self._llm.usage()
            raise

    def close(self) -> None:
        """
        Stop generating and end the MLflow run. Safe to call more than once.
        """
        self._generator.close()
