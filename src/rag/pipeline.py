"""
End-to-end RAG pipeline orchestrator.
"""

import time
from collections.abc import Generator
from dataclasses import dataclass, field

from src.llm.base import LocalLLMBase
from src.llm.embedding_client import LocalEmbeddingClient
from src.prompt_engineering.templates import RAGPromptTemplate
from src.rag.bm25_retriever import BM25Retriever, fuse_rrf
from src.rag.chunker import TextChunker
from src.rag.content_validator import ContentValidator
from src.rag.context_assembler import ContextAssembler
from src.rag.hyde import HyDETransformer
from src.rag.ingestion import DocumentLoader
from src.rag.input_sanitizer import InputSanitizer
from src.rag.output_validator import OutputValidator
from src.rag.query_rewriter import QueryRewriter
from src.rag.reranker import CrossEncoderReranker
from src.rag.retrieval_filter import RetrievalSecurityFilter
from src.rag.retriever import RetrievalResult, Retriever
from src.rag.vectorstore import ChromaVectorStore
from src.utils.logger import get_logger
from src.utils.mlflow_client import MLflowClient
from src.utils.security_logger import SecurityAuditLogger

logger = get_logger(__name__)


@dataclass
class IngestResult:
    """
    Result from document ingestion.
    """

    documents_loaded: int = 0
    chunks_created: int = 0
    embeddings_generated: int = 0
    time_elapsed: float = 0.0


@dataclass
class RAGResponse:
    """
    Result from a RAG query.

    Attributes:
        answer: Generated answer text.
        sources: Retrieved chunks used as context.
        tokens_used: Number of tokens in the generated answer.
        latency_ms: End-to-end latency in milliseconds.
        validation_passed: Whether the output passed security validation.
        validation_warnings: Warnings from the output validator if any.
    """

    answer: str = ""
    sources: list[RetrievalResult] = field(default_factory=list)
    tokens_used: int = 0
    latency_ms: float = 0.0
    validation_passed: bool = True
    validation_warnings: list[str] = field(default_factory=list)


class RAGPipeline:
    """
    Orchestrates the full RAG pipeline from document ingestion to answer generation.

    Ties together: DocumentLoader, TextChunker, Embedding, VectorStore,
    Retriever, PromptTemplate, and LLM.
    """

    def __init__(
        self,
        llm_client: LocalLLMBase,
        embedding_client: LocalEmbeddingClient,
        vectorstore: ChromaVectorStore | None = None,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        n_results: int = 5,
        chunk_strategy: str = "sentences",
        mlflow_client: MLflowClient | None = None,
    ) -> None:
        """
        Initialize the RAG pipeline.

        Args:
            llm_client: A LocalLLMBase instance for text generation.
            embedding_client: A LocalEmbeddingClient instance for embedding documents and queries.
            vectorstore: ChromaDB store. Created with defaults if None.
            chunk_size: Default chunk size for text splitting.
            chunk_overlap: Default overlap between chunks.
            n_results: Default number of retrieval results.
            chunk_strategy: Chunking strategy: "characters", "sentences", "paragraphs",
                "tokens", "recursive", or "semantic".
            mlflow_client: Optional MLflow tracking client. Created from config if None.
        """
        self._llm = llm_client
        self._embedding = embedding_client
        self._vectorstore = vectorstore or ChromaVectorStore()
        self._loader = DocumentLoader()
        self._chunker = TextChunker()
        self._retriever = Retriever(self._vectorstore, self._embedding)
        self._template = RAGPromptTemplate()
        self._rewriter = QueryRewriter(llm_client)
        self._hyde = HyDETransformer(llm_client)
        self._sanitizer = InputSanitizer()
        self._reranker = CrossEncoderReranker()
        self._bm25 = BM25Retriever()
        self._security_logger = SecurityAuditLogger()
        self._content_validator = ContentValidator(audit_logger=self._security_logger)
        self._retrieval_filter = RetrievalSecurityFilter(self._sanitizer, audit_logger=self._security_logger)
        self._context_assembler = ContextAssembler()
        self._output_validator = OutputValidator(audit_logger=self._security_logger)
        from config import get_model_config

        _hybrid_cfg = get_model_config().get("advanced_rag", {}).get("hybrid_search", {})
        self._hybrid_enabled = _hybrid_cfg.get("enabled", False)
        self._hybrid_rrf_k = _hybrid_cfg.get("rrf_k", 60)
        self._hybrid_dense_weight = _hybrid_cfg.get("dense_weight", 0.5)
        self._hybrid_sparse_weight = _hybrid_cfg.get("sparse_weight", 0.5)
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._n_results = n_results
        self._chunk_strategy = chunk_strategy
        if mlflow_client is not None:
            self._mlflow = mlflow_client
        else:
            _mlflow_cfg = get_model_config().get("mlflow", {})
            self._mlflow = MLflowClient.from_config(_mlflow_cfg)

        # Side-channel for query_stream callers (Streamlit) — sources and Layer 4 results.
        self._last_stream_sources: list[RetrievalResult] = []
        self._last_stream_validation_passed: bool = True
        self._last_stream_validation_warnings: list[str] = []

    def get_last_stream_sources(self) -> list[RetrievalResult]:
        """
        Return retrieval sources from the most recent ``query_stream`` call.

        Returns:
            List of ``RetrievalResult`` objects used as context, or empty if
            the last stream abstained or has not run yet.
        """
        return list(self._last_stream_sources)

    def get_last_stream_validation(self) -> tuple[bool, list[str]]:
        """
        Return Layer 4 output validation from the most recent ``query_stream``.

        Returns:
            Tuple of ``(passed, warnings)``. Defaults to ``(True, [])`` before
            any stream has completed generation.
        """
        return (
            self._last_stream_validation_passed,
            list(self._last_stream_validation_warnings),
        )

    def _clear_stream_side_channel(self) -> None:
        """
        Reset stream sources and validation state before a new stream query.
        """
        self._last_stream_sources = []
        self._last_stream_validation_passed = True
        self._last_stream_validation_warnings = []

    def _chunk_by_strategy(
        self,
        text: str,
        chunk_size: int,
        overlap: int,
        document_id: str,
        metadata: dict | None,
    ) -> list:
        """
        Dispatch to the appropriate chunking method based on strategy.

        Args:
            text: Document text to chunk.
            chunk_size: Maximum chunk size.
            overlap: Overlap between chunks.
            document_id: Source document ID.
            metadata: Additional metadata.

        Returns:
            List of Chunk objects.
        """
        if self._chunk_strategy == "characters":
            return self._chunker.chunk_by_characters(
                text,
                chunk_size=chunk_size,
                overlap=overlap,
                document_id=document_id,
                metadata=metadata,
            )
        elif self._chunk_strategy == "sentences":
            return self._chunker.chunk_by_sentences(
                text,
                chunk_size=chunk_size,
                overlap=max(1, overlap // 50),
                document_id=document_id,
                metadata=metadata,
            )
        elif self._chunk_strategy == "paragraphs":
            return self._chunker.chunk_by_paragraphs(
                text,
                max_chunk_size=chunk_size,
                document_id=document_id,
                metadata=metadata,
            )
        elif self._chunk_strategy == "tokens":
            return self._chunker.chunk_by_tokens(
                text,
                chunk_size=chunk_size,
                overlap=overlap,
                document_id=document_id,
                metadata=metadata,
            )
        elif self._chunk_strategy == "recursive":
            return self._chunker.chunk_recursive(
                text,
                chunk_size=chunk_size,
                overlap=overlap,
                document_id=document_id,
                metadata=metadata,
            )
        elif self._chunk_strategy == "semantic":
            return self._chunker.chunk_semantic(
                text,
                chunk_size=chunk_size,
                embedding_client=self._embedding,
                document_id=document_id,
                metadata=metadata,
            )
        else:
            logger.warning(f"Unknown chunk strategy '{self._chunk_strategy}' — falling back to sentences")
            return self._chunker.chunk_by_sentences(
                text,
                chunk_size=chunk_size,
                overlap=max(1, overlap // 50),
                document_id=document_id,
                metadata=metadata,
            )

    def ingest(
        self,
        file_path: str,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        original_name: str | None = None,
    ) -> IngestResult:
        """
        Ingest a document: load, chunk, embed, and store.

        Args:
            file_path: Path to a document file or directory.
            chunk_size: Override default chunk size.
            chunk_overlap: Override default chunk overlap.
            original_name: Original filename (useful when file_path is a temp file).

        Returns:
            IngestResult with statistics.
        """
        start = time.perf_counter()
        size = chunk_size or self._chunk_size
        overlap = chunk_overlap or self._chunk_overlap

        with self._mlflow.start_run("ingest"):
            self._mlflow.log_params(
                {
                    "chunk_size": size,
                    "chunk_overlap": overlap,
                    "chunk_strategy": self._chunk_strategy,
                    "file_path": file_path,
                }
            )

            # Load documents
            from pathlib import Path

            path = Path(file_path)
            if path.is_dir():
                documents = self._loader.load_directory(str(path))
            else:
                documents = self._loader.load(str(path))

            # Inject original filename into metadata if provided
            if original_name:
                for doc in documents:
                    doc.metadata["filename"] = original_name

            # Layer 1: Validate document content for security threats
            for doc in documents:
                doc.content = self._content_validator.validate_document(
                    doc.content, source=doc.metadata.get("source", file_path)
                )

            # Chunk each document using the configured strategy
            all_chunks = []
            for doc in documents:
                chunks = self._chunk_by_strategy(
                    doc.content,
                    chunk_size=size,
                    overlap=overlap,
                    document_id=doc.document_id,
                    metadata=doc.metadata,
                )
                all_chunks.extend(chunks)

            if not all_chunks:
                result = IngestResult(
                    documents_loaded=len(documents),
                    time_elapsed=time.perf_counter() - start,
                )
                self._mlflow.log_metrics(
                    {
                        "documents_loaded": result.documents_loaded,
                        "time_elapsed_s": result.time_elapsed,
                    }
                )
                return result

            # Generate embeddings
            texts = [chunk.content for chunk in all_chunks]
            embeddings = self._embedding.embed_documents(texts)

            # Store in vector store
            self._vectorstore.add_documents(all_chunks, embeddings)

            # Index in BM25 for hybrid search
            self._bm25.add_documents(all_chunks)

            elapsed = time.perf_counter() - start
            logger.info(f"Ingested {file_path}: {len(documents)} docs, {len(all_chunks)} chunks in {elapsed:.2f}s")

            result = IngestResult(
                documents_loaded=len(documents),
                chunks_created=len(all_chunks),
                embeddings_generated=len(embeddings),
                time_elapsed=elapsed,
            )

            self._mlflow.log_metrics(
                {
                    "documents_loaded": result.documents_loaded,
                    "chunks_created": result.chunks_created,
                    "embeddings_generated": result.embeddings_generated,
                    "time_elapsed_s": result.time_elapsed,
                }
            )

        return result

    def query(
        self,
        question: str,
        n_results: int | None = None,
        use_citations: bool = True,
        max_tokens: int = 512,
        temperature: float = 0.2,
        system_prompt: str | None = None,
        min_confidence: float = 0.3,
        history: list[dict] | None = None,
        use_reranking: bool | None = None,
        use_hybrid: bool | None = None,
        use_hyde: bool | None = None,
    ) -> RAGResponse:
        """
        Run a full RAG query: retrieve context and generate an answer.

        If no retrieved chunks meet the min_confidence threshold, returns
        a fallback response instead of generating from low-relevance context.

        Args:
            question: User's question.
            n_results: Number of chunks to retrieve.
            use_citations: Whether to ask the LLM for source citations.
            max_tokens: Maximum generation tokens.
            temperature: Generation temperature. Default 0.2 for factual retrieval.
            system_prompt: Optional system prompt override. May be a domain key
                ("default", "legal", "medical") or custom prompt text.
            min_confidence: Minimum retrieval score (0-1). Chunks below this are discarded.
            history: Conversation history for query rewriting. Each entry is
                {"role": "user"|"assistant", "content": str}.
            use_reranking: Override reranker config. None uses config default.
            use_hybrid: Override hybrid search config. None uses config default.
            use_hyde: Override HyDE config. None uses config default.

        Returns:
            RAGResponse with answer and sources.
        """
        start = time.perf_counter()
        n = n_results or self._n_results

        # Determine feature flags early for logging
        should_hyde = use_hyde if use_hyde is not None else self._hyde.enabled
        should_hybrid = use_hybrid if use_hybrid is not None else self._hybrid_enabled
        should_rerank = use_reranking if use_reranking is not None else self._reranker.enabled

        with self._mlflow.start_run("query"):
            self._mlflow.log_params(
                {
                    "model": getattr(self._llm, "model_name", "unknown"),
                    "chunk_strategy": self._chunk_strategy,
                    "n_results": n,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "min_confidence": min_confidence,
                    "use_reranking": should_rerank,
                    "use_hybrid": should_hybrid,
                    "use_hyde": should_hyde,
                    "has_history": history is not None and len(history) > 0,
                }
            )

            # Sanitize user input against prompt injection
            question = self._sanitizer.sanitize_query(question)

            # Rewrite follow-up queries into standalone search queries
            search_query = self._rewriter.rewrite(question, history or [])

            # HyDE: transform query into hypothetical document for dense retrieval
            dense_query = self._hyde.transform(search_query) if should_hyde else search_query

            # Retrieve relevant chunks with confidence filtering
            results = self._retriever.retrieve_with_threshold(dense_query, min_score=min_confidence, max_results=n)

            # Hybrid search: fuse dense + BM25 via RRF
            if should_hybrid:
                bm25_results = self._bm25.retrieve(search_query, n_results=n)
                results = fuse_rrf(
                    dense_results=results,
                    sparse_results=bm25_results,
                    k=self._hybrid_rrf_k,
                    dense_weight=self._hybrid_dense_weight,
                    sparse_weight=self._hybrid_sparse_weight,
                    top_n=n,
                )

            # Re-rank with cross-encoder if enabled
            if should_rerank and results:
                results = self._reranker.rerank(search_query, results, top_n=n)

            # Layer 2: Sanitize and filter retrieved chunks
            results = self._retrieval_filter.filter_results(results)

            # Log retrieval metrics
            if results:
                scores = [r.score for r in results if hasattr(r, "score") and r.score is not None]
                if scores:
                    self._mlflow.log_metrics(
                        {
                            "avg_retrieval_score": sum(scores) / len(scores),
                            "min_retrieval_score": min(scores),
                            "max_retrieval_score": max(scores),
                        }
                    )

            if not results:
                return RAGResponse(
                    answer=(
                        "I don't have enough confidence in the retrieved context to answer this question. "
                        "Try lowering the confidence threshold, or check that the uploaded document's text "
                        "was extracted correctly (look for the extraction preview in the upload panel)."
                    ),
                    latency_ms=(time.perf_counter() - start) * 1000,
                )

            # Format prompt — use conversational template when history is present
            context = self._retriever.format_context(results, numbered=use_citations)

            # Layer 3: Harden context assembly (before template formatting)
            resolved_system_prompt = self._template.resolve_system_prompt(system_prompt)
            if self._context_assembler.enabled:
                context = self._context_assembler.wrap_context(context)
                resolved_system_prompt = self._context_assembler.harden_system_prompt(resolved_system_prompt)

            if history:
                formatted_history = self._format_history(history)
                prompt = self._template.format_conversational(
                    question, context, formatted_history, system_prompt=resolved_system_prompt
                )
            elif use_citations:
                prompt = self._template.format_with_citations(question, context, system_prompt=resolved_system_prompt)
            else:
                prompt = self._template.format_rag_prompt(question, context, system_prompt=resolved_system_prompt)

            # Generate answer
            answer = self._llm.generate(prompt, max_tokens=max_tokens, temperature=temperature)

            # Layer 4: Validate output for injection influence
            validation_result = self._output_validator.validate_response(answer, question, context)
            if not validation_result.passed:
                logger.warning("Output validation failed for query: %s", validation_result.warnings)

            tokens = self._llm.count_tokens(answer)

            elapsed = time.perf_counter() - start
            response = RAGResponse(
                answer=answer,
                sources=results,
                tokens_used=tokens,
                latency_ms=elapsed * 1000,
                validation_passed=validation_result.passed,
                validation_warnings=list(validation_result.warnings),
            )

            # Log final metrics
            self._mlflow.log_metrics(
                {
                    "latency_ms": response.latency_ms,
                    "tokens_used": response.tokens_used,
                    "sources_count": len(response.sources),
                    "output_validation_passed": int(response.validation_passed),
                    "output_validation_warnings_count": len(response.validation_warnings),
                }
            )

        return response

    def query_stream(
        self,
        question: str,
        n_results: int | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
        system_prompt: str | None = None,
        min_confidence: float = 0.3,
        history: list[dict] | None = None,
        use_reranking: bool | None = None,
        use_hybrid: bool | None = None,
        use_hyde: bool | None = None,
    ) -> Generator[str, None, None]:
        """
        Run a RAG query with streaming output.

        If no retrieved chunks meet the min_confidence threshold, yields
        a fallback response instead of generating from low-relevance context.

        Args:
            question: User's question.
            n_results: Number of chunks to retrieve.
            max_tokens: Maximum generation tokens.
            temperature: Generation temperature. Default 0.2 for factual retrieval.
            system_prompt: Optional system prompt override. May be a domain key
                ("default", "legal", "medical") or custom prompt text.
            min_confidence: Minimum retrieval score (0-1). Chunks below this are discarded.
            history: Conversation history for query rewriting. Each entry is
                {"role": "user"|"assistant", "content": str}.
            use_reranking: Override reranker config. None uses config default.
            use_hybrid: Override hybrid search config. None uses config default.
            use_hyde: Override HyDE config. None uses config default.

        Yields:
            Text chunks as they are generated.

        Note:
            After the generator is fully consumed, call ``get_last_stream_sources()``
            and ``get_last_stream_validation()`` for citation UI and Layer 4 parity
            with ``query()``.
        """
        start = time.perf_counter()
        self._clear_stream_side_channel()

        with self._mlflow.start_run("query_stream"):
            n = n_results or self._n_results

            # Determine feature flags early for logging
            should_hyde = use_hyde if use_hyde is not None else self._hyde.enabled
            should_hybrid = use_hybrid if use_hybrid is not None else self._hybrid_enabled
            should_rerank = use_reranking if use_reranking is not None else self._reranker.enabled

            self._mlflow.log_params(
                {
                    "model": getattr(self._llm, "model_name", "unknown"),
                    "chunk_strategy": self._chunk_strategy,
                    "n_results": n,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "min_confidence": min_confidence,
                    "use_reranking": should_rerank,
                    "use_hybrid": should_hybrid,
                    "use_hyde": should_hyde,
                    "has_history": history is not None and len(history) > 0,
                    "streaming": True,
                }
            )

            # Sanitize user input against prompt injection
            question = self._sanitizer.sanitize_query(question)

            # Rewrite follow-up queries into standalone search queries
            search_query = self._rewriter.rewrite(question, history or [])

            # HyDE: transform query into hypothetical document for dense retrieval
            dense_query = self._hyde.transform(search_query) if should_hyde else search_query

            # Retrieve with confidence filtering
            results = self._retriever.retrieve_with_threshold(dense_query, min_score=min_confidence, max_results=n)

            # Hybrid search: fuse dense + BM25 via RRF
            if should_hybrid:
                bm25_results = self._bm25.retrieve(search_query, n_results=n)
                results = fuse_rrf(
                    dense_results=results,
                    sparse_results=bm25_results,
                    k=self._hybrid_rrf_k,
                    dense_weight=self._hybrid_dense_weight,
                    sparse_weight=self._hybrid_sparse_weight,
                    top_n=n,
                )

            # Re-rank with cross-encoder if enabled
            if should_rerank and results:
                results = self._reranker.rerank(search_query, results, top_n=n)

            # Layer 2: Sanitize and filter retrieved chunks
            results = self._retrieval_filter.filter_results(results)

            # Log retrieval metrics
            if results:
                scores = [r.score for r in results if hasattr(r, "score") and r.score is not None]
                if scores:
                    self._mlflow.log_metrics(
                        {
                            "avg_retrieval_score": sum(scores) / len(scores),
                            "min_retrieval_score": min(scores),
                            "max_retrieval_score": max(scores),
                        }
                    )

            if not results:
                yield "I don't have enough confidence in the retrieved context to answer this question. "
                yield (
                    "Try lowering the confidence threshold, or check that the uploaded document's text "
                    "was extracted correctly (look for the extraction preview in the upload panel)."
                )
                return

            # Expose sources for UI before tokens start flowing
            self._last_stream_sources = list(results)

            # Format prompt — use conversational template when history is present
            context = self._retriever.format_context(results, numbered=True)

            # Layer 3: Harden context assembly (before template formatting)
            resolved_system_prompt = self._template.resolve_system_prompt(system_prompt)
            if self._context_assembler.enabled:
                context = self._context_assembler.wrap_context(context)
                resolved_system_prompt = self._context_assembler.harden_system_prompt(resolved_system_prompt)

            if history:
                formatted_history = self._format_history(history)
                prompt = self._template.format_conversational(
                    question, context, formatted_history, system_prompt=resolved_system_prompt
                )
            else:
                prompt = self._template.format_with_citations(question, context, system_prompt=resolved_system_prompt)

            # Stream generation while accumulating full answer for Layer 4
            answer_parts: list[str] = []
            for token in self._llm.generate_stream(prompt, max_tokens=max_tokens, temperature=temperature):
                answer_parts.append(token)
                yield token

            answer = "".join(answer_parts)

            # Layer 4: Validate output for injection influence (parity with query())
            validation_result = self._output_validator.validate_response(answer, question, context)
            self._last_stream_validation_passed = validation_result.passed
            self._last_stream_validation_warnings = list(validation_result.warnings)
            if not validation_result.passed:
                logger.warning("Output validation failed for stream query: %s", validation_result.warnings)

            tokens = self._llm.count_tokens(answer)
            elapsed_ms = (time.perf_counter() - start) * 1000
            self._mlflow.log_metrics(
                {
                    "latency_ms": elapsed_ms,
                    "tokens_used": tokens,
                    "sources_count": len(results),
                    "output_validation_passed": int(validation_result.passed),
                    "output_validation_warnings_count": len(validation_result.warnings),
                }
            )

    @staticmethod
    def _format_history(history: list[dict]) -> str:
        """
        Format conversation history into a string for the conversational prompt.

        Args:
            history: Conversation messages as [{"role": "user/assistant", "content": str}].

        Returns:
            Formatted history string.
        """
        lines = []
        for msg in history:
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

    def summarize_document(
        self,
        document_id: str | None = None,
        batch_size: int = 10,
        max_tokens: int = 512,
        temperature: float = 0.3,
        max_batches: int = 20,
    ) -> Generator[str, None, None]:
        """
        Summarize a specific document (or all) using map-reduce.

        Splits chunks into batches, summarizes each batch (map),
        then combines partial summaries into a final coherent summary (reduce).
        Streams the final summary as it generates.

        Args:
            document_id: Target a specific document. Summarizes all if None.
            batch_size: Number of chunks to summarize per batch.
            max_tokens: Max tokens per LLM call.
            temperature: Generation temperature (low for factual summaries).
            max_batches: Maximum number of batches to process, to avoid
                context window overflow in the reduce phase.

        Yields:
            Status updates during map phase, then streamed final summary.
        """
        chunks = self._vectorstore.get_all_chunks(document_id=document_id)

        if not chunks:
            yield "No documents indexed yet. Upload and ingest a document first."
            return

        with self._mlflow.start_run("summarize_document"):
            self._mlflow.log_params(
                {
                    "batch_size": batch_size,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "max_batches": max_batches,
                    "total_chunks": len(chunks),
                    "document_id": document_id or "all",
                }
            )

            # Map phase: summarize each batch
            batches = [chunks[i : i + batch_size] for i in range(0, len(chunks), batch_size)][:max_batches]
            partial_summaries = []

            for idx, batch in enumerate(batches):
                yield f"*Summarizing section {idx + 1}/{len(batches)}...*\n\n"
                batch_text = "\n\n".join(batch)
                prompt = self._template.format_summarize_chunk(batch_text)
                summary = self._llm.generate(prompt, max_tokens=max_tokens, temperature=temperature)
                partial_summaries.append(summary)

            self._mlflow.log_metrics(
                {
                    "total_chunks": len(chunks),
                    "num_batches": len(batches),
                }
            )

            # Reduce phase: stream the final combined summary
            yield "\n**Summary:**\n\n"
            final_prompt = self._template.format_summarize_final(partial_summaries)
            yield from self._llm.generate_stream(final_prompt, max_tokens=max_tokens * 2, temperature=temperature)

    def get_pipeline_stats(self) -> dict:
        """
        Get statistics about the current pipeline state.

        Returns:
            Dict with pipeline info.
        """
        store_stats = self._vectorstore.get_collection_stats()
        return {
            "llm_model": self._llm.model_name if self._llm.model_loaded else "not loaded",
            "embedding_model": self._embedding.model_name,
            "chunk_size": self._chunk_size,
            "n_results": self._n_results,
            **store_stats,
        }
