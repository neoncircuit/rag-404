"""
Hypothetical Document Embeddings (HyDE) for query transformation.

Generates a hypothetical answer to the user's query, then embeds that
answer instead of the raw query for dense retrieval. This aligns the
query embedding with document-space, improving recall on short or
vague queries. BM25 retrieval still uses the original query text.
"""

from config import get_model_config, get_prompt_config
from src.llm.base import LocalLLMBase
from src.utils.logger import get_logger

logger = get_logger(__name__)


class HyDETransformer:
    """
    Transforms queries using Hypothetical Document Embeddings.

    Uses a local LLM to generate a hypothetical answer to the query.
    The hypothetical answer is then embedded for dense retrieval instead
    of the raw query, improving recall for vague or short queries.
    Falls back to the original query on any failure.
    """

    def __init__(
        self,
        llm: LocalLLMBase,
        config: dict | None = None,
        prompt_config: dict | None = None,
    ) -> None:
        """
        Initialize the HyDE transformer.

        Args:
            llm: A LocalLLMBase instance for generating hypothetical answers.
            config: HyDE config dict. Loaded from model_config if None.
            prompt_config: Prompt templates config dict. Loaded from prompt_templates if None.
        """
        self._llm = llm
        model_cfg = get_model_config()
        self._config = config or model_cfg.get("advanced_rag", {}).get("hyde", {})
        self._prompt_config = prompt_config or get_prompt_config()
        self._enabled = self._config.get("enabled", False)
        self._max_tokens = self._config.get("max_tokens", 256)
        self._temperature = self._config.get("temperature", 0.1)

    @property
    def enabled(self) -> bool:
        """
        Whether HyDE transformation is enabled via config.

        Returns:
            True if HyDE is enabled.
        """
        return self._enabled

    def transform(self, query: str) -> str:
        """
        Transform a query into a hypothetical document for embedding.

        If generation fails, returns the original query unchanged so
        downstream retrieval still works. The caller (pipeline) is
        responsible for checking whether HyDE is enabled.

        Args:
            query: The search query string.

        Returns:
            Hypothetical answer text, or the original query on failure.
        """
        try:
            hypothetical = self._generate_hypothetical(query)
            if hypothetical and hypothetical.strip():
                logger.debug(f"HyDE: '{query[:50]}...' -> '{hypothetical[:50]}...'")
                return hypothetical.strip()
            return query
        except Exception as e:
            logger.warning(f"HyDE generation failed, using original query: {e}")
            return query

    def _generate_hypothetical(self, query: str) -> str:
        """
        Generate a hypothetical answer to the query using the LLM.

        Args:
            query: The search query string.

        Returns:
            The LLM-generated hypothetical answer.
        """
        template = self._prompt_config.get(
            "hyde",
            "Write a detailed passage answering this question.\n\nQuestion: {question}\n\nPassage:",
        )
        prompt = template.format(question=query)
        return self._llm.generate(
            prompt,
            max_tokens=self._max_tokens,
            temperature=self._temperature,
        )
