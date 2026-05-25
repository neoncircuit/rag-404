"""
RAG chain strategies for multi-step retrieval and generation.
"""

from dataclasses import dataclass, field

from src.llm.base import LocalLLMBase
from src.llm.embedding_client import LocalEmbeddingClient
from src.prompt_engineering.templates import RAGPromptTemplate
from src.rag.retriever import Retriever
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class GenerationResult:
    """
    Result from a RAG chain generation.
    """

    answer: str
    sources: list = field(default_factory=list)
    chain_type: str = ""
    steps: int = 1


class RAGChain:
    """
    Multi-step RAG strategies that combine retrieval and generation.

    Each strategy defines a different approach to using retrieved context
    for answering questions.
    """

    def __init__(
        self,
        retriever: Retriever,
        llm_client: LocalLLMBase,
        prompt_template: RAGPromptTemplate,
    ) -> None:
        """
        Initialize the RAG chain.

        Args:
            retriever: A Retriever instance used to fetch relevant document chunks.
            llm_client: A LocalLLMBase instance used for text generation.
            prompt_template: A RAGPromptTemplate instance for formatting prompts.
        """
        self._retriever = retriever
        self._llm = llm_client
        self._template = prompt_template

    def retrieve_and_generate(
        self,
        query: str,
        n_results: int = 5,
        max_tokens: int = 512,
        temperature: float = 0.7,
    ) -> GenerationResult:
        """
        Single-step RAG: retrieve then generate.

        Args:
            query: User question.
            n_results: Number of chunks to retrieve.
            max_tokens: Maximum generation tokens.
            temperature: Generation temperature.

        Returns:
            GenerationResult with answer and sources.
        """
        # Retrieve
        results = self._retriever.retrieve(query, n_results=n_results)
        context = self._retriever.format_context(results, numbered=True)

        # Generate
        prompt = self._template.format_with_citations(query, context)
        answer = self._llm.generate(
            prompt, max_tokens=max_tokens, temperature=temperature
        )

        return GenerationResult(
            answer=answer,
            sources=results,
            chain_type="retrieve_and_generate",
        )

    def iterative_retrieval(
        self,
        query: str,
        n_rounds: int = 2,
        n_results: int = 3,
        max_tokens: int = 512,
        temperature: float = 0.7,
    ) -> GenerationResult:
        """
        Multi-round retrieval: refine the query based on initial results.

        Round 1: Retrieve and generate a preliminary answer.
        Round 2+: Use the answer to refine the query and retrieve more context.

        Args:
            query: User question.
            n_rounds: Number of retrieval rounds.
            n_results: Results per round.
            max_tokens: Max generation tokens.
            temperature: Generation temperature.

        Returns:
            GenerationResult with refined answer.
        """
        all_results = []
        current_query = query

        for round_num in range(n_rounds):
            results = self._retriever.retrieve(current_query, n_results=n_results)
            all_results.extend(results)

            context = self._retriever.format_context(all_results, numbered=True)
            prompt = self._template.format_with_citations(current_query, context)
            answer = self._llm.generate(
                prompt, max_tokens=max_tokens, temperature=temperature
            )

            if round_num < n_rounds - 1:
                # Refine query for next round
                current_query = f"{query} (considering: {answer[:200]})"

            logger.debug(f"Iterative retrieval round {round_num + 1}/{n_rounds}")

        # Deduplicate results by chunk_id
        seen = set()
        unique_results = []
        for r in all_results:
            if r.chunk.chunk_id not in seen:
                seen.add(r.chunk.chunk_id)
                unique_results.append(r)

        return GenerationResult(
            answer=answer,
            sources=unique_results,
            chain_type="iterative_retrieval",
            steps=n_rounds,
        )

    def summarize_then_answer(
        self,
        query: str,
        n_results: int = 10,
        max_tokens: int = 512,
        temperature: float = 0.7,
    ) -> GenerationResult:
        """
        Two-step: first summarize long context, then answer the question.

        Useful when many chunks are retrieved and the combined context
        is too long for the LLM's context window.

        Args:
            query: User question.
            n_results: Number of chunks to retrieve.
            max_tokens: Max tokens for final answer.
            temperature: Generation temperature.

        Returns:
            GenerationResult.
        """
        # Retrieve many chunks
        results = self._retriever.retrieve(query, n_results=n_results)
        full_context = self._retriever.format_context(results)

        # Step 1: Summarize the context
        summary_prompt = (
            f"Summarize the following text, focusing on information relevant to "
            f"this question: {query}\n\nText:\n{full_context}\n\nSummary:"
        )
        summary = self._llm.generate(
            summary_prompt, max_tokens=max_tokens, temperature=0.3
        )

        # Step 2: Answer using the summary
        answer_prompt = self._template.format_rag_prompt(query, summary)
        answer = self._llm.generate(
            answer_prompt, max_tokens=max_tokens, temperature=temperature
        )

        return GenerationResult(
            answer=answer,
            sources=results,
            chain_type="summarize_then_answer",
            steps=2,
        )
