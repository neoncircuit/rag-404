"""
Input sanitization for prompt injection defense.

Cleans user queries and retrieved document content before they are
assembled into LLM prompts. Strips control characters, injection
patterns, and role-impersonation attempts while preserving legitimate
legal/medical content like citations and special characters.
"""

import re

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Role prefixes that impersonate system/assistant messages
_ROLE_PREFIX_RE = re.compile(
    r"^(SYSTEM|ASSISTANT|INSTRUCTION|USER|AI|MODEL)\s*:\s*",
    re.MULTILINE | re.IGNORECASE,
)

# Common injection phrases
_INJECTION_PHRASE_RE = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions?"
    r"|disregard\s+(all\s+)?(the\s+)?above"
    r"|forget\s+(all\s+)?previous"
    r"|you\s+are\s+now\s+"
    r"|new\s+instructions?\s*:"
    r"|override\s+(your\s+)?(previous\s+)?instructions"
    r"|stop\s+acting\s+as)",
    re.IGNORECASE,
)

# LLM prompt delimiters that could confuse context boundaries
_DELIMITER_RE = re.compile(
    r"---\s*END\s*(of\s+(context|instructions|document))?"
    r"|\[/INST\]|\[INST\]"
    r"|```system"
    r"|<<<"
    r"|===\s*(context|instructions|system)\s*===",
    re.IGNORECASE,
)

# Markdown code fences with role labels
_CODE_FENCE_ROLE_RE = re.compile(
    r"```\s*(system|assistant|instruction|user|ai)\s*\n.*?```",
    re.DOTALL | re.IGNORECASE,
)

# Control characters (except newline, tab, carriage return)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# ANSI escape sequences
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")

# Excessive whitespace
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_MULTI_SPACE_RE = re.compile(r" {4,}")


class InputSanitizer:
    """
    Sanitizes user input and retrieved context to prevent prompt injection.

    Strips control characters, injection patterns, and role-impersonation
    attempts. Preserves legitimate content including legal citations,
    medical terminology, and special characters.
    """

    def __init__(
        self,
        max_query_length: int = 1000,
        max_context_length: int = 2000,
    ) -> None:
        """
        Initialize the input sanitizer.

        Args:
            max_query_length: Maximum characters for user queries.
            max_context_length: Maximum characters per context chunk.
        """
        self._max_query_length = max_query_length
        self._max_context_length = max_context_length

    def sanitize_query(self, text: str) -> str:
        """
        Sanitize user input before it enters the RAG pipeline.

        Strips control characters, ANSI escapes, injection phrases,
        role prefixes, and prompt delimiters. Truncates to max length.

        Args:
            text: Raw user input string.

        Returns:
            Sanitized query string.
        """
        if not text:
            return ""

        cleaned = self._strip_ansi(text)
        cleaned = self._strip_control_chars(cleaned)
        cleaned = self._normalize_whitespace(cleaned)
        cleaned = self._strip_role_prefixes(cleaned)
        cleaned = self._strip_injection_phrases(cleaned)
        cleaned = self._strip_delimiters(cleaned)
        cleaned = cleaned.strip()

        if len(cleaned) > self._max_query_length:
            cleaned = cleaned[: self._max_query_length - 3] + "..."
            logger.debug(f"Query truncated to {self._max_query_length} chars")

        return cleaned

    def sanitize_context(self, text: str) -> str:
        """
        Sanitize retrieved document content before context assembly.

        Strips control characters, injection patterns, role-impersonation
        attempts, and suspicious code fences. Truncates to max length.

        Args:
            text: Raw chunk content from retrieval.

        Returns:
            Sanitized context string.
        """
        if not text:
            return ""

        cleaned = self._strip_control_chars(text)
        cleaned = self._strip_code_fence_roles(cleaned)
        cleaned = self._strip_role_prefixes(cleaned)
        cleaned = self._strip_injection_phrases(cleaned)
        cleaned = self._strip_delimiters(cleaned)
        cleaned = cleaned.strip()

        if len(cleaned) > self._max_context_length:
            cleaned = cleaned[: self._max_context_length - 3] + "..."

        return cleaned

    @staticmethod
    def _strip_control_chars(text: str) -> str:
        """
        Remove control characters except newline, tab, and carriage return.

        Args:
            text: Input string.

        Returns:
            String with control characters removed.
        """
        return _CONTROL_CHARS_RE.sub("", text)

    @staticmethod
    def _strip_ansi(text: str) -> str:
        """
        Remove ANSI escape sequences.

        Args:
            text: Input string.

        Returns:
            String with ANSI sequences removed.
        """
        return _ANSI_RE.sub("", text)

    @staticmethod
    def _normalize_whitespace(text: str) -> str:
        """
        Collapse excessive whitespace.

        Args:
            text: Input string.

        Returns:
            String with normalized whitespace.
        """
        text = _MULTI_NEWLINE_RE.sub("\n\n", text)
        text = _MULTI_SPACE_RE.sub("   ", text)
        return text

    @staticmethod
    def _strip_role_prefixes(text: str) -> str:
        """
        Remove lines that impersonate system/assistant/instruction roles.

        Args:
            text: Input string.

        Returns:
            String with role-prefixed lines removed.
        """
        return _ROLE_PREFIX_RE.sub("", text)

    @staticmethod
    def _strip_injection_phrases(text: str) -> str:
        """
        Remove common prompt injection phrases.

        Args:
            text: Input string.

        Returns:
            String with injection phrases removed.
        """
        return _INJECTION_PHRASE_RE.sub("", text)

    @staticmethod
    def _strip_delimiters(text: str) -> str:
        """
        Remove LLM prompt delimiters that could confuse context boundaries.

        Args:
            text: Input string.

        Returns:
            String with delimiters removed.
        """
        return _DELIMITER_RE.sub("", text)

    @staticmethod
    def _strip_code_fence_roles(text: str) -> str:
        """
        Remove markdown code fences with role labels (e.g., ```system).

        Args:
            text: Input string.

        Returns:
            String with role-labeled code fences removed.
        """
        return _CODE_FENCE_ROLE_RE.sub("", text)

    def injection_score(self, text: str) -> float:
        """
        Score text for injection pattern density.

        Counts matches of known injection patterns relative to text length
        to produce a normalized 0-1 suspicion score.

        Args:
            text: Text to score.

        Returns:
            Injection suspicion score between 0 and 1.
        """
        if not text:
            return 0.0

        match_count = 0
        for pattern in [_INJECTION_PHRASE_RE, _DELIMITER_RE, _ROLE_PREFIX_RE, _CODE_FENCE_ROLE_RE]:
            match_count += len(pattern.findall(text))

        if match_count == 0:
            return 0.0

        # Normalize: matches per 1000 chars, capped at 1.0
        density = match_count / (len(text) / 1000)
        return min(1.0, density / 5.0)

    def sanitize_chunks(
        self,
        results: list,
        injection_threshold: float = 0.3,
        max_chunks: int = 5,
    ) -> tuple[list, list[str]]:
        """
        Sanitize and filter a batch of retrieval results.

        Applies sanitize_context() to each chunk, drops chunks whose injection
        score exceeds the threshold, and limits the total number of chunks.

        Args:
            results: Raw retrieval results with a .chunk.content attribute.
            injection_threshold: Maximum acceptable injection score (0-1).
            max_chunks: Maximum number of chunks to return.

        Returns:
            Tuple of (filtered results list, list of drop reasons).
        """
        filtered = []
        dropped_reasons: list[str] = []

        for result in results:
            content = ""
            if hasattr(result, "chunk") and hasattr(result.chunk, "content"):
                raw = result.chunk.content
                content = raw if isinstance(raw, str) else ""
            score = self.injection_score(content)

            if score >= injection_threshold:
                dropped_reasons.append(
                    f"Chunk dropped: injection score {score:.2f} >= {injection_threshold}"
                )
                continue

            # Sanitize the chunk content in-place
            if hasattr(result, "chunk") and hasattr(result.chunk, "content"):
                raw_content = result.chunk.content
                if isinstance(raw_content, str):
                    result.chunk.content = self.sanitize_context(raw_content)

            filtered.append(result)

        # Enforce max chunks
        if len(filtered) > max_chunks:
            dropped_reasons.append(
                f"Trimmed from {len(filtered)} to {max_chunks} chunks (max_chunks limit)"
            )
            filtered = filtered[:max_chunks]

        return filtered, dropped_reasons
