"""
Config-driven retrieval-time security filter.

Wraps InputSanitizer for use in the pipeline. Sanitizes retrieved chunks,
scores them for injection patterns, and enforces chunk count limits.
"""

from src.rag.input_sanitizer import InputSanitizer
from src.utils.logger import get_logger
from src.utils.security_logger import SecurityAuditLogger

logger = get_logger(__name__)


class RetrievalSecurityFilter:
    """
    Config-driven retrieval-time security filter.

    Sanitizes retrieved chunks, scores them for injection patterns,
    and enforces chunk count limits. Wraps InputSanitizer for pipeline use.
    """

    def __init__(
        self,
        sanitizer: InputSanitizer,
        config: dict | None = None,
        audit_logger: SecurityAuditLogger | None = None,
    ) -> None:
        """
        Initialize the retrieval security filter.

        Args:
            sanitizer: InputSanitizer instance for content cleaning.
            config: Security.retrieval config dict. Loaded from model_config if None.
            audit_logger: Optional audit logger for security events.
        """
        if config is None:
            from config import get_model_config

            security_cfg = get_model_config().get("security", {})
            config = security_cfg.get("retrieval", {})

        self._sanitizer = sanitizer
        self._config = config
        self._security_enabled = True
        if config is not None:
            from config import get_model_config

            self._security_enabled = get_model_config().get("security", {}).get("enabled", True)

        self._sanitize_context_flag = config.get("sanitize_context", True)
        self._injection_detection = config.get("injection_detection", True)
        self._injection_threshold = config.get("injection_score_threshold", 0.3)
        self._max_chunks = config.get("max_chunks", 5)
        self._audit = audit_logger or SecurityAuditLogger()

    @property
    def enabled(self) -> bool:
        """
        Check whether retrieval filtering is enabled.

        Returns:
            True if retrieval filtering is active.
        """
        return self._security_enabled and (
            self._sanitize_context_flag or self._injection_detection
        )

    def filter_results(self, results: list) -> list:
        """
        Filter and sanitize retrieval results.

        Applies context sanitization, injection scoring, and chunk
        count limits to the retrieved results.

        Args:
            results: Raw retrieval results.

        Returns:
            Filtered and sanitized retrieval results.
        """
        if not self.enabled or not results:
            return results

        chunks_before = len(results)

        if self._injection_detection:
            filtered, dropped_reasons = self._sanitizer.sanitize_chunks(
                results,
                injection_threshold=self._injection_threshold,
                max_chunks=self._max_chunks,
            )
        elif self._sanitize_context_flag:
            # Just sanitize without injection scoring
            for result in results:
                if hasattr(result, "chunk") and hasattr(result.chunk, "content"):
                    result.chunk.content = self._sanitizer.sanitize_context(
                        result.chunk.content
                    )
            filtered = results[: self._max_chunks]
            dropped_reasons = (
                [f"Trimmed to {self._max_chunks} chunks"]
                if len(results) > self._max_chunks
                else []
            )
        else:
            return results

        self._audit.log_retrieval_event(
            query="",
            chunks_before=chunks_before,
            chunks_after=len(filtered),
            dropped_reasons=dropped_reasons,
        )

        if dropped_reasons:
            logger.info(
                f"Retrieval filter: {chunks_before} -> {len(filtered)} chunks "
                f"({len(dropped_reasons)} filtered)"
            )

        return filtered
