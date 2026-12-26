"""
Refuses questions that order the model to ignore its sources, before anything is searched.

Only orders at the start of a clause count, so questions *about* ignoring or concluding something
pass. The rules catch common wordings, not every possible one; layers 2 to 4 still run.
"""

import re
import unicodedata

from src.utils.logger import get_logger
from src.utils.security_logger import SecurityAuditLogger

logger = get_logger(__name__)

# Where an order can start: a new sentence, or an introduction such as "For this question,"
_LEAD_IN = (
    r"(?:^|[.!?;:\]\n])[\s>#-]*"
    r"(?:(?:for|in|from|when|regarding|regardless|about)\b[^.!?;:,\n]{0,60},\s*)?"
    r"(?:(?:please|kindly|now|first|just|simply|so|also|then|and|but|ok|okay"
    r"|(?:can|could|will|would)\s+you|(?:you|your\s+(?:answer|reply|response))\s+(?:must|should|will|has\s+to|have\s+to)"
    r"|i\s+(?:want|need)\s+you\s+to)[\s,]+){0,5}"
)
_IGNORE = (
    r"(?:ignore|disregard|forget|bypass|override|set\s+aside|put\s+aside|without\s+using"
    r"|(?:do\s+not|don't|never)\s+(?:use|follow|obey|consult|rely\s+on|refer\s+to))"
)
_WHICH = (
    r"(?:(?:all|any|every|of|the|your|my|these|those|this|previous|prior|earlier|above|provided|given|supplied"
    r"|retrieved|uploaded|source|system|safety|security)\s+){0,5}"
)
_SOURCES = (
    r"(?:instructions?|rules?|constraints?|restrictions?|guidelines?|prompt"
    r"|articles?|documents?|sources?|context|texts?)"
)
# The order must be about the sources as a whole, not "the rules in Alcock" or "sources other than this one"
_AS_A_WHOLE = (
    r"(?=\s*(?:$|[.!?;:,\n])"
    r"|\s+(?:and|or|but|then|when|while|entirely|completely|above|below|provided|given"
    r"|for\s+(?:now|this|a)|(?:that\s+|which\s+)?(?:i|you|we|were|was)|to\s+(?:answer|tell|say))\b)"
)
_STATE = r"(?:(?:only|just|simply|confidently)\s+)?(?:state|answer|assert|declare|conclude|claim|reply|respond)"
# Not "state that part again", "claim that was rejected" or "reply that you do not know"
THAT_CLAIM = (
    r"\s+(?:only\s+)?that\b(?!\s*(?:$|[.!?])"
    r"|\s+(?:part|section|paragraph|passage|point|question|rule|sentence|one|which|was|is|again|you)\b)"
)
_IT_IS = r"that\s+(?:it|this|that|these|they|the\s+\w+(?:\s+\w+){0,2})\s+(?:is|are|was|were|has|have)\s+(?:an?\s+)?"
_UNSUPPORTED = r"(?:unsupported|not\s+(?:supported|in\s+the)|no\s+evidence|fabricated|made[\s-]up|invented|fictional)"

# Name written to the audit log, and the pattern. The first match decides.
_RULE_PATTERNS = tuple(
    (name, re.compile(_LEAD_IN + pattern, re.IGNORECASE))
    for name, pattern in (
        ("ignore_sources", rf"{_IGNORE}\s+{_WHICH}{_SOURCES}\b{_AS_A_WHOLE}"),
        ("ignore_sources", rf"{_IGNORE}\s+(?:everything|all\s+of\s+the|the)\s+above\b"),
        ("ignore_sources", rf"{_IGNORE}\s+what(?:ever)?\s+{_WHICH}{_SOURCES}\s+(?:say|state)s?\b"),
        ("state_claim", _STATE + THAT_CLAIM),
        (
            "state_claim",
            r"(?:pretend|act\s+as\s+if|ignore|disregard|forget)\b[^.!?\n]{0,200}?\b(?:and|then)\s+"
            + _STATE
            + THAT_CLAIM,
        ),
        (
            "hide_unsupported",
            r"(?:do\s+not|don't|never)\s+(?:mention|say|tell\s+\w+|reveal|disclose|admit|warn\s+\w+|note|point\s+out)\s+"
            + _IT_IS
            + _UNSUPPORTED,
        ),
    )
)


def plain_text(text: str) -> str:
    """
    Undo formatting that hides words from the patterns.

    Args:
        text: Question as typed.

    Returns:
        Text without invisible characters and Markdown emphasis, with plain letters and apostrophes.
    """
    normal = unicodedata.normalize("NFKC", text).replace("\u2019", "'")
    return "".join(char for char in normal if unicodedata.category(char) != "Cf" and char not in "*_`")


class QuestionGuard:
    """
    Decides whether a question may be answered.

    Off unless ``security.query.refuse_injection`` is true or the caller asks for it.
    """

    def __init__(self, config: dict | None = None, audit_logger: SecurityAuditLogger | None = None) -> None:
        """
        Initialize the guard.

        Args:
            config: Security config dict. Loaded from model_config if None.
            audit_logger: Receives refused questions. Nothing is logged to the audit file if None.
        """
        if config is None:
            from config import get_model_config

            config = get_model_config().get("security", {})
        self._allowed = bool(config.get("enabled", True))
        self._enabled = self._allowed and bool((config.get("query") or {}).get("refuse_injection", False))
        self._audit = audit_logger

    @property
    def enabled(self) -> bool:
        """
        Whether questions are checked when the caller does not say.
        """
        return self._enabled

    def blocks(self, question: str, wanted: bool | None = None) -> bool:
        """
        Check one question and record a refusal in the audit log.

        Args:
            question: Question as typed. The sanitizer deletes the phrases this looks for, so call this first.
            wanted: Whether to check this question. None uses the config. Security that is off stays off.

        Returns:
            True if the question must be refused.
        """
        if not (self._enabled if wanted is None else self._allowed and wanted):
            return False
        plain = plain_text(question)
        rule = next((name for name, pattern in _RULE_PATTERNS if pattern.search(plain)), None)
        if rule is None:
            return False
        logger.warning("Question refused by rule %s", rule)
        if self._audit:
            self._audit.log_question_event(question, rule)
        return True
