"""
Model steps of a summary: fact sheet, partial summaries, and combining them until they fit in one prompt.
"""

from __future__ import annotations

from collections.abc import Generator

from src.handlers.error_handler import ModelLoadError
from src.llm.base import LocalLLMBase
from src.prompt_engineering.templates import RAGPromptTemplate
from src.rag.answer_stream import AnswerStream
from src.rag.citation_check import drop_unsupported
from src.rag.context_assembler import ContextAssembler
from src.rag.summary_facts import FactSheet
from src.rag.summary_sections import group_texts, text_size


class SummarySteps:
    """
    Builds the prompts of a summary, hardened by layer 3, and runs the ones whose text is not shown.
    """

    def __init__(self, llm: LocalLLMBase, template: RAGPromptTemplate, context_assembler: ContextAssembler) -> None:
        """
        Use the parts of the pipeline.

        Args:
            llm: Model client.
            template: Prompt templates.
            context_assembler: Security layer 3.
        """
        self._llm = llm
        self._template = template
        self._assembler = context_assembler
        self.facts = FactSheet()

    def write_facts(self, texts: list[str], limit: int) -> Generator[str, None, str]:
        """
        Let the model write the fact sheet from the start and the end of the document.

        Returns:
            The sheet without made-up citations, wrapped as untrusted text. Empty if nothing is left.
        """
        prompt = self._harden(self.facts.sheet_prompt(self._wrap(self.facts.request(texts, limit))))
        text = yield from self._write(prompt, self.facts.max_tokens, 0.0)
        text = drop_unsupported(text, "\n".join(texts)).strip()
        return self._wrap(text) if text else ""

    def read_sections(
        self,
        stream: AnswerStream,
        sections: list[list[str]],
        facts: str,
        limit: int,
        max_tokens: int,
        temperature: float,
    ) -> Generator[str, None, tuple[str, int]]:
        """
        Turn the sections into the prompt for the final text. A single section needs no partial summary.

        Returns:
            The prompt, empty if the model wrote nothing, and the number of parts it wrote nothing about.
        """
        if len(sections) == 1:
            return self._section_prompt(sections[0], facts), 0
        summaries = []
        skipped = 0
        for index, section in enumerate(sections, start=1):
            stream.set_progress("read", index, len(sections))
            text = yield from self._write(self._section_prompt(section, facts), max_tokens, temperature)
            if text:
                summaries.append(text)
            else:
                skipped += len(section)
        if not summaries:
            return "", skipped
        summaries = yield from self._shorten(stream, summaries, facts, limit, max_tokens, temperature)
        return self._combine_prompt(summaries, facts), skipped

    def _section_prompt(self, texts: list[str], facts: str) -> str:
        """
        Build the prompt for document text, hardened by layer 3.
        """
        text = self._wrap("\n\n".join(texts))
        if facts:
            return self._harden(self.facts.section_prompt(facts, text))
        return self._harden(self._template.format_summarize_chunk(text))

    def _combine_prompt(self, summaries: list[str], facts: str) -> str:
        """
        Build the prompt for partial summaries. They come from the document, so they are not trusted either.
        """
        texts = [self._wrap(text) for text in summaries]
        if facts:
            return self._harden(self.facts.final_prompt(facts, texts))
        return self._harden(self._template.format_summarize_final(texts))

    def _wrap(self, text: str) -> str:
        """
        Mark text as untrusted content.
        """
        return self._assembler.wrap_context(text) if self._assembler.enabled else text

    def _harden(self, prompt: str) -> str:
        """
        Put the security rules before a prompt.
        """
        return self._assembler.harden_system_prompt(prompt) if self._assembler.enabled else prompt

    def _write(self, prompt: str, max_tokens: int, temperature: float) -> Generator[str, None, str]:
        """
        Generate text that is not shown.

        Yields:
            Empty text once before and after each token, so progress shows at once and the caller can stop.

        Returns:
            The generated text.
        """
        yield ""
        tokens = []
        for token in self._llm.generate_stream(prompt, max_tokens=max_tokens, temperature=temperature):
            tokens.append(token)
            yield ""
        return "".join(tokens).strip()

    def _shorten(
        self, stream: AnswerStream, summaries: list[str], facts: str, limit: int, max_tokens: int, temperature: float
    ) -> Generator[str, None, list[str]]:
        """
        Combine neighbouring summaries until all fit in one prompt.

        Returns:
            Fewer summaries, or the same ones if they fit already.
        """
        while len(summaries) > 1 and sum(map(text_size, summaries)) > limit:
            groups = group_texts(summaries, limit)
            if len(groups) == len(summaries):
                # Pairs always make progress
                groups = [summaries[at : at + 2] for at in range(0, len(summaries), 2)]
            shorter = []
            for index, group in enumerate(groups, start=1):
                stream.set_progress("combine", index, len(groups))
                if len(group) == 1:
                    shorter.extend(group)
                    continue
                text = yield from self._write(self._combine_prompt(group, facts), max_tokens, temperature)
                if not text:
                    raise ModelLoadError(self._llm.model_name, "wrote no text while combining summaries")
                shorter.append(text)
            summaries = shorter
        return summaries
