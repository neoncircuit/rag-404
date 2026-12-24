"""
Security audit logger for the 4-layer defense system.

Writes structured JSONL events to a dedicated log file for security
auditing. All logging calls become no-ops when audit logging is disabled.
"""

import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from config import resolve_path
from src.utils.logger import get_logger

if TYPE_CHECKING:
    from src.rag.output_validator import OutputValidationResult

logger = get_logger(__name__)


class SecurityAuditLogger:
    """
    Audit logger for security events across all four defense layers.

    Writes structured JSONL entries to a dedicated file. Respects the
    security.audit.enabled config flag. When disabled, all logging
    calls become no-ops with zero overhead.
    """

    def __init__(self, config: dict | None = None) -> None:
        """
        Initialize the security audit logger.

        Args:
            config: Security config dict. Loaded from model_config if None.
        """
        if config is None:
            from config import get_model_config

            config = get_model_config().get("security", {})

        self._audit_config = config.get("audit", {})
        self._security_enabled = config.get("enabled", True)
        self._log_clean = self._audit_config.get("log_clean_content", False)
        self._log_file = resolve_path(self._audit_config.get("log_file", "data/security_audit.log"))

    @property
    def enabled(self) -> bool:
        """
        Check whether audit logging is active.

        Returns:
            True if both security and audit logging are enabled.
        """
        return self._security_enabled and self._audit_config.get("enabled", True)

    def log_question_event(self, query: str, rule: str) -> None:
        """
        Log a question that was refused before retrieval.

        Args:
            query: The question as typed (truncated for logging).
            rule: Name of the rule that matched.
        """
        if not self.enabled:
            return

        self._write_event({"layer": "query", "action": "refused", "rule": rule, "query": query[:200]})

    def log_ingestion_event(
        self,
        source: str,
        action: str,
        details: str,
        injection_score: float = 0.0,
    ) -> None:
        """
        Log an ingestion-time security event.

        Args:
            source: File path or document identifier.
            action: Event type: "accepted", "cleaned", or "rejected".
            details: Human-readable description of the event.
            injection_score: Computed injection suspicion score (0-1).
        """
        if not self.enabled:
            return

        if action == "accepted" and not self._log_clean:
            return

        self._write_event(
            {
                "layer": "ingestion",
                "source": source,
                "action": action,
                "details": details,
                "injection_score": round(injection_score, 4),
            }
        )

    def log_retrieval_event(
        self,
        query: str,
        chunks_before: int,
        chunks_after: int,
        dropped_reasons: list[str],
    ) -> None:
        """
        Log a retrieval-time security event.

        Args:
            query: The search query (truncated for logging).
            chunks_before: Number of chunks before filtering.
            chunks_after: Number of chunks after filtering.
            dropped_reasons: Why chunks were dropped.
        """
        if not self.enabled:
            return

        if not dropped_reasons and not self._log_clean:
            return

        self._write_event(
            {
                "layer": "retrieval",
                "query": query[:200],
                "chunks_before": chunks_before,
                "chunks_after": chunks_after,
                "dropped_count": chunks_before - chunks_after,
                "dropped_reasons": dropped_reasons,
            }
        )

    def log_output_event(
        self,
        query: str,
        result: "OutputValidationResult",
    ) -> None:
        """
        Log an output validation event.

        Args:
            query: The user query (truncated for logging).
            result: The OutputValidationResult with scores and warnings.
        """
        if not self.enabled:
            return

        if result.passed and not self._log_clean:
            return

        self._write_event(
            {
                "layer": "output",
                "query": query[:200],
                "passed": result.passed,
                "injection_influence_score": round(result.injection_influence_score, 4),
                "topic_divergence_score": round(result.topic_divergence_score, 4),
                "exfiltration_risk_score": round(result.exfiltration_risk_score, 4),
                "warnings": result.warnings,
            }
        )

    def _write_event(self, event: dict) -> None:
        """
        Write a structured JSONL event to the audit log file.

        Args:
            event: Event dictionary to serialize and append.
        """
        event["timestamp"] = datetime.now(timezone.utc).isoformat()
        try:
            self._log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError as e:
            logger.warning(f"Failed to write security audit event: {e}")
