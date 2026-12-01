"""
RAG prompt templates for formatting context and queries.
"""

from config import get_prompt_config
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RAGPromptTemplate:
    """
    Manages RAG-specific prompt templates.

    Templates define how retrieved context is injected into prompts
    sent to the local LLM.
    """

    def __init__(self, config: dict | None = None):
        """
        Initialize with prompt configuration.

        Args:
            config: Prompt config dict. Loaded from YAML if None.
        """
        self._config = config or get_prompt_config()

    def resolve_system_prompt(self, system_prompt: str | None = None) -> str:
        """
        Resolve a system prompt value to its full text.

        Accepts either a domain key ("default", "legal", "medical") or a
        custom prompt string. Domain keys are expanded using the configured
        ``system_prompts`` map; unknown strings are returned unchanged so
        callers can still supply custom system prompts.

        Args:
            system_prompt: A domain key, custom prompt text, or None.

        Returns:
            The resolved system prompt text.
        """
        if not system_prompt:
            return self.get_system_prompt("default")

        prompts = self._config.get("system_prompts", {})
        if system_prompt in prompts:
            return prompts[system_prompt]

        return system_prompt

    def get_system_prompt(self, domain: str = "default") -> str:
        """
        Get a system prompt for a specific domain.

        Args:
            domain: One of "default", "legal", "medical".

        Returns:
            System prompt string.
        """
        prompts = self._config.get("system_prompts", {})
        return prompts.get(domain, prompts.get("default", "You are a helpful assistant."))

    def format_rag_prompt(
        self,
        query: str,
        context: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Format a RAG prompt with context and query.

        Args:
            query: User's question.
            context: Retrieved context text.
            system_prompt: Optional system prompt override. May be a domain
                key ("default", "legal", "medical") or custom prompt text.

        Returns:
            Formatted prompt ready for the LLM.
        """
        sys_prompt = self.resolve_system_prompt(system_prompt)
        template = self._config.get("rag_template", "Context:\n{context}\n\nQuestion: {query}\n\nAnswer:")

        body = template.format(context=context, query=query)
        return f"{sys_prompt}\n\n{body}"

    def format_with_citations(
        self,
        query: str,
        numbered_context: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Format a prompt that asks the LLM to cite sources.

        Args:
            query: User's question.
            numbered_context: Context with numbered sources.
            system_prompt: Optional system prompt override. May be a domain
                key ("default", "legal", "medical") or custom prompt text.

        Returns:
            Formatted prompt.
        """
        sys_prompt = self.resolve_system_prompt(system_prompt)
        template = self._config.get(
            "rag_with_citations",
            "Context documents:\n{numbered_context}\n\nQuestion: {query}\n\nAnswer with citations:",
        )

        body = template.format(numbered_context=numbered_context, query=query)
        return f"{sys_prompt}\n\n{body}"

    def format_summarize_chunk(self, text: str) -> str:
        """
        Format a prompt to summarize a single document chunk or batch.

        Args:
            text: Document text to summarize.

        Returns:
            Formatted summarization prompt.
        """
        template = self._config.get("summarize_chunk", "Summarize the following text concisely:\n\n{text}\n\nSummary:")
        return template.format(text=text)

    def format_summarize_final(self, summaries: list[str]) -> str:
        """
        Format a prompt to combine partial summaries into a final summary.

        Args:
            summaries: List of partial summary strings from each batch.

        Returns:
            Formatted final summarization prompt.
        """
        combined = "\n\n---\n\n".join(f"Part {i + 1}:\n{s}" for i, s in enumerate(summaries))
        template = self._config.get(
            "summarize_final", "Combine these summaries into one coherent summary:\n\n{summaries}\n\nFinal summary:"
        )
        return template.format(summaries=combined)

    def format_conversational(
        self,
        query: str,
        context: str,
        history: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Format a multi-turn conversational RAG prompt.

        Args:
            query: Current question.
            context: Retrieved context for current question.
            history: Formatted conversation history.
            system_prompt: Optional system prompt override. May be a domain
                key ("default", "legal", "medical") or custom prompt text.

        Returns:
            Formatted prompt.
        """
        sys_prompt = self.resolve_system_prompt(system_prompt)
        template = self._config.get(
            "conversational", "Previous conversation:\n{history}\n\nContext:\n{context}\n\nQuestion: {query}\n\nAnswer:"
        )

        body = template.format(history=history, context=context, query=query)
        return f"{sys_prompt}\n\n{body}"
