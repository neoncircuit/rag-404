"""
Summarizes whole documents in sections, through security layers 2 to 4.
"""

from __future__ import annotations

import time
from collections.abc import Generator

from src.handlers.error_handler import SecurityValidationError
from src.llm.base import LocalLLMBase
from src.prompt_engineering.templates import RAGPromptTemplate
from src.rag.answer_stream import AnswerStream
from src.rag.context_assembler import ContextAssembler
from src.rag.document_guard import removal_notes
from src.rag.output_validator import OutputValidator
from src.rag.pdf_regions import label_region
from src.rag.retrieval_filter import RetrievalSecurityFilter
from src.rag.summary_sections import BYTES_PER_TOKEN, group_texts, split_chunks
from src.rag.summary_steps import SummarySteps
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
        self._filter = retrieval_filter
        self._validator = output_validator
        self._mlflow = mlflow
        self._steps = SummarySteps(llm, template, context_assembler)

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
            if self._steps.facts.enabled and len(sections) > 1 and len({chunk.document_id for chunk in chunks}) == 1:
                stream.set_progress("read", 1, len(sections))
                facts = yield from self._steps.write_facts(kept, limit)
            if facts:
                limit = self._steps.facts.limit(limit)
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

            prompt, skipped = yield from self._steps.read_sections(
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
