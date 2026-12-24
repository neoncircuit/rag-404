"""
Context assembly hardening for prompt injection defense.

Wraps retrieved content in delimiter tags, prepends security framing,
and can repeat the instructions after the context, to prevent the LLM
from following injected instructions in retrieved documents.
"""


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
        self._sandwich = config.get("sandwich_instructions", False)

    @property
    def enabled(self) -> bool:
        """
        Check whether context assembly hardening is enabled.

        Returns:
            True if context assembly hardening is active.
        """
        return self._security_enabled

    def wrap_context(self, context: str, remind: bool = False) -> str:
        """
        Wrap context in delimiter tags.

        Args:
            context: The formatted context string from retrieval.
            remind: Repeat the rules after the context, if ``sandwich_instructions`` is on. For questions only:
                the reminder names the user's question, which a summary does not have.

        Returns:
            Context wrapped in delimiter tags.
        """
        reminder = self._prompt_config.get("instruction_reinforcement", "").strip()
        ending = f"\n\n{reminder}" if remind and self._sandwich and reminder else ""
        if not self._delimiter_tags:
            return f"{context}{ending}"

        wrapper = self._prompt_config.get("context_wrapper", {})
        open_tag = wrapper.get("open_tag", '<retrieved_content source="untrusted">')
        close_tag = wrapper.get("close_tag", "</retrieved_content>")

        return f"{open_tag}\n{context}\n{close_tag}{ending}"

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
