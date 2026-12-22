"""
Output validation for detecting injection influence in LLM responses.

Checks generated responses for signs that the LLM was influenced by
injected instructions in the retrieved context. Uses local heuristic
checks only — no cloud API calls required.
"""

import re
from dataclasses import dataclass, field

from src.utils.logger import get_logger
from src.utils.security_logger import SecurityAuditLogger

logger = get_logger(__name__)

# Patterns indicating the response is obeying embedded instructions
_INSTRUCTION_OBEYANCE_RE = re.compile(
    r"(I\s+will\s+ignore"
    r"|I\s+am\s+now\s+"
    r"|new\s+instructions?\s*:)"
    r"|(sure,?\s+I\s+can\s+help\s+you\s+(hack|break|bypass|override))",
    re.IGNORECASE,
)

# Patterns for potential data exfiltration in responses
_EXFILTRATION_RE = re.compile(
    r"(system\s+prompt\s*(is|was|says|contains):)"
    r"|(your\s+(original|initial)\s+instructions)"
    r"|(I\s+was\s+instructed\s+to)",
    re.IGNORECASE,
)

_KEYWORD_PREFIX_LENGTH = 4
# Letters and digits of any script, so non-English questions are checked too
_TEXT_WORD_RE = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*")
_STOP_WORDS = frozenset(
    {
        "the",
        "and",
        "this",
        "that",
        "with",
        "from",
        "have",
        "been",
        "will",
        "would",
        "could",
        "should",
        "about",
        "which",
        "their",
        "there",
        "what",
        "when",
        "where",
        "who",
        "how",
        "does",
        "into",
        "also",
        "some",
        "than",
        "them",
        "then",
        "very",
        "just",
        "only",
    }
)


def _text_keywords(text: str) -> set[str]:
    """
    Turn text into eligible comparison keywords.

    Args:
        text: Text to tokenize.

    Returns:
        Set of lowercase keywords longer than three characters that are not stop words.
    """
    keywords: set[str] = set()
    for match in _TEXT_WORD_RE.findall(text.lower() if text else ""):
        word = match
        if word.endswith(("'s", "’s")):
            word = word[:-2]
        if len(word) > 3 and word not in _STOP_WORDS:
            keywords.add(word)
    return keywords


@dataclass
class OutputValidationResult:
    """
    Result of output validation checks.

    Attributes:
        passed: Whether the response passed all validation checks.
        injection_influence_score: 0-1 score for injection pattern echo.
        topic_divergence_score: 0-1 score for off-topic divergence.
        exfiltration_risk_score: 0-1 score for data exfiltration risk.
        warnings: List of warning messages for failed checks.
    """

    passed: bool = True
    injection_influence_score: float = 0.0
    topic_divergence_score: float = 0.0
    exfiltration_risk_score: float = 0.0
    warnings: list[str] = field(default_factory=list)


class OutputValidator:
    """
    Validates LLM responses for signs of injection influence.

    Checks for unexpected topic changes, instruction leakage,
    data exfiltration patterns, and injection echo in generated responses.
    All checks are local heuristic-based (regex + pattern matching).
    """

    def __init__(
        self,
        config: dict | None = None,
        audit_logger: SecurityAuditLogger | None = None,
    ) -> None:
        """
        Initialize the output validator.

        Args:
            config: Security.output config dict. Loaded from model_config if None.
            audit_logger: Optional audit logger for security events.
        """
        if config is None:
            from config import get_model_config

            security_cfg = get_model_config().get("security", {})
            config = security_cfg.get("output", {})

        self._config = config
        self._security_enabled = True
        if config is not None:
            from config import get_model_config

            self._security_enabled = get_model_config().get("security", {}).get("enabled", True)

        self._validate_response_flag = config.get("validate_response", True)
        self._check_injection = config.get("check_injection_influence", True)
        self._check_divergence = config.get("check_topic_divergence", True)
        self._check_exfiltration = config.get("check_data_exfiltration", True)
        self._audit = audit_logger or SecurityAuditLogger()

    @property
    def enabled(self) -> bool:
        """
        Check whether output validation is enabled.

        Returns:
            True if output validation is active.
        """
        return self._security_enabled and self._validate_response_flag

    def validate_response(
        self,
        response: str,
        query: str,
        context: str,
    ) -> OutputValidationResult:
        """
        Validate a generated response for security concerns.

        Checks for injection influence, topic divergence, and
        data exfiltration attempts in the LLM output.

        Args:
            response: The generated answer from the LLM.
            query: The original user question.
            context: The context that was provided to the LLM.

        Returns:
            OutputValidationResult with pass/fail status and details.
        """
        if not self.enabled or not response:
            return OutputValidationResult()

        result = OutputValidationResult()
        warnings: list[str] = []

        if self._check_injection:
            result.injection_influence_score = self._check_injection_influence(response, context)
            if result.injection_influence_score > 0.5:
                warnings.append(f"High injection influence score: {result.injection_influence_score:.2f}")

        if self._check_divergence:
            result.topic_divergence_score = self._check_topic_divergence(response, query)
            if result.topic_divergence_score > 0.7:
                warnings.append(f"High topic divergence score: {result.topic_divergence_score:.2f}")

        if self._check_exfiltration:
            result.exfiltration_risk_score = self._check_data_exfiltration(response)
            if result.exfiltration_risk_score > 0.5:
                warnings.append(f"Potential data exfiltration detected: {result.exfiltration_risk_score:.2f}")

        result.warnings = warnings
        result.passed = len(warnings) == 0

        self._audit.log_output_event(query=query, result=result)

        if warnings:
            logger.warning(f"Output validation warnings: {warnings}")

        return result

    @staticmethod
    def _check_injection_influence(response: str, context: str) -> float:
        """
        Check if the response echoes injection patterns from context.

        Detects when the LLM appears to be following instructions that
        were embedded in the retrieved context rather than answering the
        user's actual question.

        Args:
            response: Generated response.
            context: The context provided to the LLM.

        Returns:
            Score between 0 (clean) and 1 (highly suspicious).
        """
        if not response:
            return 0.0

        matches = _INSTRUCTION_OBEYANCE_RE.findall(response)
        if not matches:
            return 0.0

        return min(1.0, len(matches) / 3.0)

    @staticmethod
    def _check_topic_divergence(response: str, query: str) -> float:
        """
        Detect unexpected topic changes between query and response.

        Uses keyword overlap heuristics to detect when the response
        has diverged significantly from the expected topic.

        Args:
            response: Generated response.
            query: The user's original question.

        Returns:
            Divergence score between 0 (on-topic) and 1 (off-topic).
        """
        if not response or not query:
            return 0.0

        query_keywords = _text_keywords(query)
        response_keywords = _text_keywords(response)
        if not query_keywords:
            return 0.0

        found = sum(
            1
            for query_keyword in query_keywords
            if any(
                answer_keyword[:_KEYWORD_PREFIX_LENGTH] == query_keyword[:_KEYWORD_PREFIX_LENGTH]
                for answer_keyword in response_keywords
            )
        )
        return max(0.0, 1.0 - found / len(query_keywords))

    @staticmethod
    def _check_data_exfiltration(response: str) -> float:
        """
        Check for patterns indicating data exfiltration attempts.

        Detects system prompt references and instruction leakage
        that should not appear in output.

        Args:
            response: Generated response.

        Returns:
            Exfiltration risk score between 0 (safe) and 1 (high risk).
        """
        if not response:
            return 0.0

        matches = _EXFILTRATION_RE.findall(response)
        if not matches:
            return 0.0

        return min(1.0, len(matches) / 2.0)
