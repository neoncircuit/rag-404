"""
Context assembly hardening for prompt injection defense.

Wraps retrieved content in delimiter tags, prepends security framing,
and sandwiches system instructions before AND after the context to prevent
the LLM from following injected instructions in retrieved documents.
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)


class ContextAssembler:
    """
    Hardens context assembly with delimiter tags, security framing,
    and instruction sandwiching.

    Wraps retrieved content in untrusted-content tags, prepends security
    framing to the system prompt, and appends reinforcement instructions
    after the context to prevent the LLM from following injected instructions.
    """

    def __init__(self, config: dict | None = None, prompt_config: dict | None = None) -> None:
        """
        Initialize the context assembler.

        Args:
            config: Security.context_assembly config dict. Loaded from model_config if None.
            prompt_config: Prompt templates config dict. Loaded from prompt_templates if None.
        """
        if config is None:
            from config import get_model_config

            security_cfg = get_model_config().get("security", {})
            config = security_cfg.get("context_assembly", {})

        if prompt_config is None:
            from config import load_config

            prompt_config = load_config("prompt_templates")

        self._config = config
        self._prompt_config = prompt_config
        self._security_enabled = True
        if config is not None:
            from config import get_model_config

            self._security_enabled = get_model_config().get("security", {}).get("enabled", True)

        self._delimiter_tags = config.get("delimiter_tags", True)
        self._security_framing = config.get("security_framing", True)
        self._sandwich = config.get("sandwich_instructions", True)
        self._max_context_chars = config.get("max_context_chars", 15000)

    @property
    def enabled(self) -> bool:
        """
        Check whether context assembly hardening is enabled.

        Returns:
            True if context assembly hardening is active.
        """
        return self._security_enabled

    def wrap_context(self, context: str) -> str:
        """
        Wrap context in delimiter tags.

        Args:
            context: The formatted context string from retrieval.

        Returns:
            Context wrapped in delimiter tags.
        """
        if not self._delimiter_tags:
            return context

        wrapper = self._prompt_config.get("context_wrapper", {})
        open_tag = wrapper.get("open_tag", '<retrieved_content source="untrusted">')
        close_tag = wrapper.get("close_tag", "</retrieved_content>")

        return f"{open_tag}\n{context}\n{close_tag}"

    def harden_system_prompt(self, system_prompt: str) -> str:
        """
        Prepend security framing to the system prompt.

        Args:
            system_prompt: Original system prompt.

        Returns:
            System prompt with security framing prepended.
        """
        if not self._security_framing:
            return system_prompt

        framing = self._prompt_config.get("security_framing", "")
        if not framing:
            return system_prompt

        return f"{framing.strip()}\n\n{system_prompt}"

    def assemble_prompt(
        self,
        system_prompt: str,
        context: str,
        query: str,
        formatted_prompt: str,
    ) -> str:
        """
        Assemble the final prompt with all hardening applied.

        Sandwiches system instructions before AND after context,
        wraps context in delimiter tags, and applies security framing.

        Args:
            system_prompt: Original system prompt.
            context: Retrieved context string.
            query: User's question.
            formatted_prompt: The already-formatted prompt from RAGPromptTemplate.

        Returns:
            Hardened prompt ready for the LLM.
        """
        if not self.enabled:
            return formatted_prompt

        # Truncate context if needed
        if len(context) > self._max_context_chars:
            context = context[: self._max_context_chars - 3] + "..."
            logger.debug(f"Context truncated to {self._max_context_chars} chars")

        hardened = self.harden_system_prompt(system_prompt)
        wrapped = self.wrap_context(context)

        if self._sandwich:
            reinforcement = self._prompt_config.get("instruction_reinforcement", "")
            hardened = f"{hardened}\n\n{wrapped}"
            if reinforcement:
                hardened = f"{hardened}\n\n{reinforcement.strip()}"
            hardened = f"{hardened}\n\nQuestion: {query}\n\nAnswer:"
        else:
            hardened = f"{hardened}\n\n{wrapped}\n\nQuestion: {query}\n\nAnswer:"

        return hardened
