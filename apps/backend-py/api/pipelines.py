"""
Assembles the pipeline of the chat, and the second one that compare mode needs.
"""

from src.eval.run_config import CONFIGURATIONS
from src.handlers.error_handler import ModelLoadError
from src.llm.base import LocalLLMBase
from src.llm.embedding_client import LocalEmbeddingClient
from src.rag.pipeline import RAGPipeline
from src.rag.reranker import CrossEncoderReranker
from src.rag.vectorstore import ChromaVectorStore

CHROMA_FOLDER = "data/embeddings/chroma"
COPY_SUFFIX = "-full"
FULL_STRATEGY = CONFIGURATIONS["full"]["chunk_strategy"]


def load_embedding(config: dict) -> LocalEmbeddingClient:
    """
    Load the embedding model.

    Args:
        config: Model configuration.

    Returns:
        Client with a loaded model.
    """
    embedding_config = config.get("embedding", {})
    embedding = LocalEmbeddingClient(
        model_name=embedding_config.get("default_model", "all-MiniLM-L6-v2"),
        cache_dir=embedding_config.get("model_cache_dir"),
    )
    embedding.load_model()
    return embedding


class FullCopy:
    """
    Second copy of the open collection, with the chunks that ``full`` was measured with.

    It is an ordinary collection named ``<open collection>-full``, so it can be seen and deleted in the page.
    """

    def __init__(self) -> None:
        """
        Prepare without opening or loading anything.
        """
        self._store: ChromaVectorStore | None = None
        self._pipeline: RAGPipeline | None = None

    @staticmethod
    def is_ready(store: ChromaVectorStore) -> bool:
        """
        Check that the copy holds the documents of the open collection, cut the right way.

        Args:
            store: Store of the open collection.

        Returns:
            False if there is no such copy, or nothing to compare.
        """
        name = store.collection_name + COPY_SUFFIX
        if name not in store.list_collections():
            return False
        copied = store.document_strategies(name)
        originals = store.document_strategies(store.collection_name)
        return bool(copied) and copied == {document_id: {FULL_STRATEGY} for document_id in originals}

    def pipeline(self, store: ChromaVectorStore, llm: LocalLLMBase, embedding: LocalEmbeddingClient) -> RAGPipeline:
        """
        Return the pipeline on the copy, creating an empty copy if there is none.

        Args:
            store: Store of the open collection. It stays there.
            llm: Client shared with the chat.
            embedding: Client shared with the chat.

        Returns:
            Pipeline with the re-ranker loaded.

        Raises:
            ModelLoadError: If the re-ranker is missing. The pipeline would skip it without a word.
        """
        if self._pipeline is None:
            reranker = CrossEncoderReranker()
            if not reranker.ensure_loaded():
                raise ModelLoadError("re-ranker", "full cannot answer without it")
            self._store = ChromaVectorStore(CHROMA_FOLDER, store.collection_name + COPY_SUFFIX)
            self._pipeline = RAGPipeline(llm, embedding, self._store, chunk_strategy=FULL_STRATEGY, reranker=reranker)
        # Every time, because the page may have opened another collection, or deleted the copy
        self._store.switch_collection(store.collection_name + COPY_SUFFIX)
        return self._pipeline
