"""
Query rewriting for multi-turn conversations.

Rewrites follow-up questions into self-contained search queries
using conversation history, so the retrieval step can find relevant
chunks even when the question contains pronouns or implicit context.
"""

from config import get_model_config, get_prompt_config
from src.llm.base import LocalLLMBase
from src.utils.logger import get_logger

logger = get_logger(__name__)


class QueryRewriter:
    """
    Rewrites conversational follow-up questions into standalone queries.

    Uses a local LLM to resolve pronouns, references, and implicit context
    from conversation history into a self-contained search query suitable
    for embedding-based retrieval.
    """

    def __init__(
        self,
        llm: LocalLLMBase,
        config: dict | None = None,
        prompt_config: dict | None = None,
    ) -> None:
        """
        Initialize the query rewriter.

        Args:
            llm: A LocalLLMBase instance used for rewriting.
            config: Query rewriting config dict. Loaded from model_config if None.
            prompt_config: Prompt templates config dict. Loaded from prompt_templates if None.
        """
        self._llm = llm
        model_cfg = get_model_config()
        self._config = config or model_cfg.get("advanced_rag", {}).get("query_rewriting", {})
        self._prompt_config = prompt_config or get_prompt_config()
        self._enabled = self._config.get("enabled", True)
        self._max_history_turns = self._config.get("max_history_turns", 4)
        self._max_rewrite_tokens = self._config.get("max_rewrite_tokens", 128)
        self._rewrite_temperature = self._config.get("rewrite_temperature", 0.0)

    def rewrite(self, question: str, history: list[dict]) -> str:
        """
        Rewrite a follow-up question into a standalone search query.

        If rewriting is disabled, history is empty, or only one user turn
        exists (no conversational context to resolve), returns the original
        question unchanged.

        Args:
            question: The user's current question.
            history: Conversation history as [{"role": "user/assistant", "content": str}].

        Returns:
            A self-contained search query string.
        """
        if not self._enabled:
            return question

        if not history or len(history) < 2:
            return question

        # Only rewrite if there's at least one prior exchange
        has_exchange = any(msg["role"] == "assistant" for msg in history)
        if not has_exchange:
            return question

        formatted_history = self._format_history(history)

        try:
            rewritten = self._do_rewrite(question, formatted_history)
            if rewritten and rewritten.strip():
                logger.debug(f"Query rewritten: '{question}' -> '{rewritten.strip()}'")
                return rewritten.strip()
            return question
        except Exception as e:
            logger.warning(f"Query rewriting failed, using original: {e}")
            return question

    def _do_rewrite(self, question: str, formatted_history: str) -> str:
        """
        Call the LLM to perform the rewrite.

        Args:
            question: The user's current question.
            formatted_history: Formatted conversation history string.

        Returns:
            The LLM's rewritten query string.
        """
        template = self._prompt_config.get(
            "query_rewrite",
            "Rewrite this follow-up into a standalone question.\n\n"
            "History:\n{history}\n\nFollow-up: {question}\n\nStandalone question:",
        )
        prompt = template.format(history=formatted_history, question=question)
        return self._llm.generate(
            prompt,
            max_tokens=self._max_rewrite_tokens,
            temperature=self._rewrite_temperature,
        )

    def _format_history(self, history: list[dict]) -> str:
        """
        Format conversation history into a string for the rewrite prompt.

        Takes the most recent turns up to max_history_turns pairs.

        Args:
            history: Conversation history messages.

        Returns:
            Formatted history string.
        """
        max_messages = self._max_history_turns * 2
        recent = history[-max_messages:]

        lines = []
        for msg in recent:
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            lines.append(f"{role}: {content}")
        return "\n".join(lines)
