"""
Summarizes whole documents in sections, through security layers 2 to 4.
"""

from __future__ import annotations

import time
from collections.abc import Generator

from src.handlers.error_handler import ModelLoadError, SecurityValidationError
from src.llm.base import LocalLLMBase
from src.prompt_engineering.templates import RAGPromptTemplate
from src.rag.answer_stream import AnswerStream
from src.rag.context_assembler import ContextAssembler
from src.rag.document_guard import removal_notes
from src.rag.output_validator import OutputValidator
from src.rag.pdf_regions import label_region
from src.rag.retrieval_filter import RetrievalSecurityFilter
from src.rag.summary_facts import FactSheet
from src.rag.summary_sections import BYTES_PER_TOKEN, group_texts, split_chunks, text_size
from src.rag.vectorstore import ChromaVectorStore
from src.utils.mlflow_client import MLflowClient

NO_DOCUMENTS = "No documents indexed yet. Upload and ingest a document first."
PROMPT_TOKENS = 400  # Room for the instructions around the text


class DocumentSummarizer:
    """
    Summarizes sections that fit in the model's context, then combines them in as many rounds as needed.
    """

    def __init__(
        self,
        llm: LocalLLMBase,
        vectorstore: ChromaVectorStore,
        template: RAGPromptTemplate,
        retrieval_filter: RetrievalSecurityFilter,
        context_assembler: ContextAssembler,
        output_validator: OutputValidator,
        mlflow: MLflowClient,
    ) -> None:
        """
        Use the parts of the pipeline.

        Args:
            llm: Model client.
            vectorstore: Holds the chunks.
            template: Prompt templates.
            retrieval_filter: Security layer 2.
            context_assembler: Security layer 3.
            output_validator: Security layer 4.
            mlflow: Tracking client.
        """
        self._llm = llm
        self._vectorstore = vectorstore
        self._template = template
        self._filter = retrieval_filter
        self._assembler = context_assembler
        self._validator = output_validator
        self._mlflow = mlflow
        self._facts = FactSheet()

    def run(self, stream: AnswerStream, document_id: str | None, temperature: float) -> Generator[str, None, None]:
        """
        Write the summary, recording progress and results on ``stream``.

        Args:
            stream: Receives progress, the layer 4 result and the time.
            document_id: Document to summarize, or None for the whole collection.
            temperature: Generation temperature.

        Yields:
            Text of the summary. Empty text while the sections are read, so the caller can show progress or stop.

        Raises:
            SecurityValidationError: If layer 2 leaves nothing to summarize.
            ModelLoadError: If the model writes nothing when it combines summaries.
        """
        start = time.perf_counter()
        chunks = self._vectorstore.get_index_chunks(document_id)
        if not chunks:
            stream.set_validation(True, [])
            yield NO_DOCUMENTS
            return

        with self._mlflow.start_run("summarize_document"):
            output_tokens = self._llm.context_size // 4
            limit = max(1, (self._llm.context_size - output_tokens - PROMPT_TOKENS) * BYTES_PER_TOKEN)
            parts = split_chunks(chunks, max(1, limit // 4))
            total = len(parts)

            # Layer 2, for every part: the usual limit of a few chunks is meant for questions
            results = self._filter.filter_results(parts, max_chunks=total)
            kept = [label_region(result.chunk.content, result.chunk.metadata) for result in results]
            if not kept:
                raise SecurityValidationError("retrieval", "Every part of the document was filtered out")
            sections = group_texts(kept, limit)
            facts = ""
            if self._facts.enabled and len(sections) > 1 and len({chunk.document_id for chunk in chunks}) == 1:
                stream.set_progress("read", 1, len(sections))
                facts = yield from self._write_facts(kept, limit)
            if facts:
                limit = self._facts.limit(limit)
                sections = group_texts(kept, limit)
            self._mlflow.log_params(
                {
                    "model": self._llm.model_name,
                    "temperature": temperature,
                    "section_bytes": limit,
                    "document_id": document_id or "all",
                    "fact_sheet": bool(facts),
                }
            )

            prompt, skipped = yield from self._read_sections(
                stream, sections, facts, limit, output_tokens // 2, temperature
            )
            unused = total - len(kept) + skipped

            answer = ""
            if prompt:
                for token in self._llm.generate_stream(prompt, max_tokens=output_tokens, temperature=temperature):
                    answer += token
                    yield token

            # Layer 4. Without a question, its topic check does not apply
            result = self._validator.validate_response(answer, query="", context="")
            note = [f"{unused} of {total} parts of the document were not used in this summary."] if unused else []
            stream.set_validation(result.passed, [*result.warnings, *removal_notes(kept), *note])
            elapsed_ms = (time.perf_counter() - start) * 1000
            stream.set_latency(elapsed_ms)
            self._mlflow.log_metrics(
                {
                    "latency_ms": elapsed_ms,
                    "total_chunks": len(chunks),
                    "num_sections": len(sections),
                    "unused_parts": unused,
                    "output_validation_passed": int(result.passed),
                }
            )

    def _write_facts(self, texts: list[str], limit: int) -> Generator[str, None, str]:
        """
        Let the model write the fact sheet from the start and the end of the document.

        Returns:
            The sheet, wrapped as untrusted text. Empty if the model wrote nothing.
        """
        prompt = self._harden(self._facts.sheet_prompt(self._wrap(self._facts.request(texts, limit))))
        text = yield from self._write(prompt, self._facts.max_tokens, 0.0)
        return self._wrap(text) if text else ""

    def _read_sections(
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
            return self._harden(self._facts.section_prompt(facts, text))
        return self._harden(self._template.format_summarize_chunk(text))

    def _combine_prompt(self, summaries: list[str], facts: str) -> str:
        """
        Build the prompt for partial summaries. They come from the document, so they are not trusted either.
        """
        texts = [self._wrap(text) for text in summaries]
        if facts:
            return self._harden(self._facts.final_prompt(facts, texts))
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
