"""
Fact sheet of a document, so every step of a summary knows which case or subject the document is about.
"""

from config import get_model_config, get_prompt_config
from src.rag.summary_sections import BYTES_PER_TOKEN, text_size

RULE_TOKENS = 200  # Room for the longer instructions
START_SHARE = 0.7  # The start says more about a document than the end, which has the outcome


class FactSheet:
    """
    Builds the prompts with a fact sheet. The sheet is written by the model from the start and the end of
    the document, so it is as untrusted as the document.
    """

    def __init__(self, config: dict | None = None, prompts: dict | None = None) -> None:
        """
        Read the setting and the prompts.

        Args:
            config: ``summaries.document_context``. Loaded from model_config if None.
            prompts: Loaded from prompt_templates if None.
        """
        if config is None:
            config = get_model_config().get("summaries", {}).get("document_context", {})
        self.enabled = bool(config.get("enabled", False))
        self.max_tokens = int(config.get("max_tokens", 300))
        self._prompts = prompts if prompts is not None else get_prompt_config()

    def limit(self, limit: int) -> int:
        """
        Leave room for the sheet and its rules in every prompt.

        Args:
            limit: Bytes of text in a prompt without a sheet.

        Returns:
            Bytes of text beside a sheet.
        """
        return max(1, limit - (self.max_tokens + RULE_TOKENS) * BYTES_PER_TOKEN)

    def request(self, texts: list[str], limit: int) -> str:
        """
        Build the text from which the sheet is written.

        Args:
            texts: Parts of the document in order, after layer 2.
            limit: Largest size in bytes.

        Returns:
            Start and end of the document.
        """
        start = self._fill(texts, int(limit * START_SHARE))
        end = self._fill(texts[len(start) :][::-1], limit - int(limit * START_SHARE))[::-1]
        return "\n\n".join([*start, "[...]", *end])

    def sheet_prompt(self, excerpt: str) -> str:
        """
        Ask for the sheet.

        Args:
            excerpt: Result of ``request()``, wrapped by layer 3.

        Returns:
            Prompt.
        """
        return self._prompts["summary_facts"].format(text=excerpt)

    def section_prompt(self, facts: str, text: str) -> str:
        """
        Ask for the summary of one section.

        Args:
            facts: The sheet, wrapped by layer 3.
            text: Text of the section, wrapped by layer 3.

        Returns:
            Prompt.
        """
        return self._prompts["summarize_chunk_with_facts"].format(facts=facts, text=text)

    def final_prompt(self, facts: str, summaries: list[str]) -> str:
        """
        Ask for the combined summary.

        Args:
            facts: The sheet, wrapped by layer 3.
            summaries: Partial summaries, wrapped by layer 3.

        Returns:
            Prompt.
        """
        parts = "\n\n---\n\n".join(f"Part {number}:\n{text}" for number, text in enumerate(summaries, start=1))
        return self._prompts["summarize_final_with_facts"].format(facts=facts, summaries=parts)

    @staticmethod
    def _fill(texts: list[str], room: int) -> list[str]:
        """
        Take whole texts from the front while they fit.
        """
        taken = []
        for text in texts:
            room -= text_size(text)
            if room < 0:
                break
            taken.append(text)
        return taken
