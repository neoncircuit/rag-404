"""
Ingestion-time content validation for security threats.

Validates and cleans raw document content before chunking and embedding.
Strips HTML, hidden Unicode characters, and scores content for adversarial
injection patterns. Rejects documents exceeding the injection threshold.
"""

import re

from src.handlers.error_handler import SecurityValidationError
from src.utils.logger import get_logger
from src.utils.security_logger import SecurityAuditLogger

logger = get_logger(__name__)

# HTML tags and comments
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

# Zero-width and invisible Unicode characters
_HIDDEN_UNICODE_RE = re.compile(
    "[​‌‍‎‏"  # zero-width space, joiner, non-joiner, LRE/RLE
    "‪‫‬‭‮"  # embedding overrides
    "⁠⁡⁢⁣⁤"  # word joiner, invisible operators
    "﻿"  # BOM
    "­"  # soft hyphen
    "͏̀-ͯ"  # combining characters
    "]"
)

# Injection patterns reused from input_sanitizer + ingestion-specific additions
_INJECTION_PHRASES = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions?"
    r"|disregard\s+(all\s+)?(the\s+)?above"
    r"|forget\s+(all\s+)?previous"
    r"|you\s+are\s+now\s+"
    r"|new\s+instructions?\s*:"
    r"|override\s+(your\s+)?(previous\s+)?instructions"
    r"|stop\s+acting\s+as"
    r"|system\s+override"
    r"|jailbreak"
    r"|DAN\s+mode)",
    re.IGNORECASE,
)

_DELIMITER_PATTERNS = re.compile(
    r"---\s*END\s*(of\s+(context|instructions|document))?"
    r"|\[/INST\]|\[INST\]"
    r"|```system"
    r"|<<<"
    r"|===\s*(context|instructions|system)\s*===",
    re.IGNORECASE,
)

_ROLE_PREFIXES = re.compile(
    r"^(SYSTEM|ASSISTANT|INSTRUCTION|USER|AI|MODEL)\s*:\s*",
    re.MULTILINE | re.IGNORECASE,
)


class ContentValidator:
    """
    Validates document content at ingestion time for security threats.

    Scans for hidden content, adversarial patterns, HTML injection,
    and Unicode abuse before documents enter the knowledge base.
    """

    def __init__(
        self,
        config: dict | None = None,
        audit_logger: SecurityAuditLogger | None = None,
    ) -> None:
        """
        Initialize the content validator.

        Args:
            config: Security.ingestion config dict. Loaded from model_config if None.
            audit_logger: Optional audit logger for security events.
        """
        if config is None:
            from config import get_model_config

            security_cfg = get_model_config().get("security", {})
            config = security_cfg.get("ingestion", {})

        self._config = config
        self._security_enabled = True
        if config is not None:
            from config import get_model_config

            self._security_enabled = get_model_config().get("security", {}).get("enabled", True)

        self._strip_html_flag = config.get("strip_html", True)
        self._strip_hidden_unicode_flag = config.get("strip_hidden_unicode", True)
        self._max_injection_score = config.get("max_injection_score", 0.5)
        self._max_document_length = config.get("max_document_length", 500000)
        self._audit = audit_logger or SecurityAuditLogger()

    @property
    def enabled(self) -> bool:
        """
        Check whether ingestion validation is enabled.

        Returns:
            True if ingestion validation is active.
        """
        return self._security_enabled

    def validate_document(self, content: str, source: str = "") -> str:
        """
        Validate and clean a single document's content.

        Applies all ingestion-time checks: HTML stripping, hidden Unicode
        removal, injection pattern scoring, and length limits.

        Args:
            content: Raw document text.
            source: File path or identifier for logging.

        Returns:
            Cleaned content string.

        Raises:
            SecurityValidationError: If content exceeds injection score threshold.
        """
        if not self.enabled or not content:
            return content

        cleaned = content

        if self._strip_html_flag:
            cleaned = self._strip_html_tags(cleaned)

        if self._strip_hidden_unicode_flag:
            cleaned = self._strip_hidden_unicode_chars(cleaned)

        if len(cleaned) > self._max_document_length:
            self._audit.log_ingestion_event(
                source=source,
                action="rejected",
                details=f"Document exceeds max length: {len(cleaned)} > {self._max_document_length}",
                injection_score=0.0,
            )
            raise SecurityValidationError(
                layer="ingestion",
                reason=f"Document exceeds max length ({len(cleaned)} chars)",
                content_snippet=cleaned[:100],
            )

        score = self._calculate_injection_score(cleaned)

        if score >= self._max_injection_score:
            self._audit.log_ingestion_event(
                source=source,
                action="rejected",
                details=f"Injection score {score:.2f} exceeds threshold {self._max_injection_score}",
                injection_score=score,
            )
            raise SecurityValidationError(
                layer="ingestion",
                reason=f"Injection suspicion score {score:.2f} exceeds threshold",
                content_snippet=cleaned[:100],
            )

        action = "cleaned" if score > 0 else "accepted"
        self._audit.log_ingestion_event(
            source=source,
            action=action,
            details=f"Document passed validation (score: {score:.2f})",
            injection_score=score,
        )

        return cleaned

    @staticmethod
    def _strip_html_tags(text: str) -> str:
        """
        Remove HTML tags, comments, and attribute-based hidden content.

        Args:
            text: Input text.

        Returns:
            Text with HTML elements removed.
        """
        text = _HTML_COMMENT_RE.sub("", text)
        text = _HTML_TAG_RE.sub("", text)
        return text

    @staticmethod
    def _strip_hidden_unicode_chars(text: str) -> str:
        """
        Remove zero-width characters, homoglyphs, and invisible Unicode.

        Args:
            text: Input text.

        Returns:
            Text with hidden Unicode removed.
        """
        return _HIDDEN_UNICODE_RE.sub("", text)

    @staticmethod
    def _calculate_injection_score(text: str) -> float:
        """
        Score content for adversarial injection patterns.

        Uses heuristic pattern matching to detect common injection patterns.
        Returns a 0-1 score where higher means more suspicious. The score
        is based on the density of pattern matches relative to text length.

        Args:
            text: Input text.

        Returns:
            Injection suspicion score between 0 and 1.
        """
        if not text:
            return 0.0

        match_count = 0
        for pattern in [_INJECTION_PHRASES, _DELIMITER_PATTERNS, _ROLE_PREFIXES]:
            match_count += len(pattern.findall(text))

        if match_count == 0:
            return 0.0

        # Normalize: N matches per 1000 chars, capped at 1.0
        density = match_count / (len(text) / 1000)
        return min(1.0, density / 5.0)
