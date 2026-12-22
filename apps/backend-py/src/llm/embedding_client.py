"""
Local embedding client using Sentence Transformers.

Generates vector embeddings for documents and queries entirely offline.
Models are downloaded once and cached locally.
"""

from config import resolve_path
from src.handlers.error_handler import EmbeddingError
from src.utils.logger import get_logger

logger = get_logger(__name__)


class LocalEmbeddingClient:
    """
    Embedding client wrapping Sentence Transformers for local inference.

    Converts text into dense vector representations for similarity search.
    All processing happens locally -- no API calls.
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        cache_dir: str | None = None,
        normalize: bool = True,
    ) -> None:
        """
        Initialize the embedding client.

        Args:
            model_name: Sentence Transformer model name or local path.
            cache_dir: Directory to cache downloaded models.
            normalize: Whether to L2-normalize embeddings.
        """
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._normalize = normalize
        self._model = None
        self._dimension: int = 0

    def load_model(self, model_name: str | None = None, **kwargs) -> None:
        """
        Load the embedding model.

        Args:
            model_name: Override model name. Defaults to init value.
            **kwargs: Additional SentenceTransformer options.
        """
        from sentence_transformers import SentenceTransformer

        name = model_name or self._model_name
        cache_dir = kwargs.get("cache_dir", self._cache_dir)
        if cache_dir:
            cache_dir = str(resolve_path(cache_dir))

        try:
            load_kwargs = {}
            if cache_dir:
                load_kwargs["cache_folder"] = cache_dir

            # Use cached model files without network calls when available.
            # Falls back to downloading on first run.
            try:
                self._model = SentenceTransformer(name, local_files_only=True, **load_kwargs)
            except OSError:
                logger.info(f"Model not cached locally, downloading: {name}")
                self._model = SentenceTransformer(name, **load_kwargs)

            self._model_name = name

            # Read dimension from model config to avoid a CUDA warmup encode
            self._dimension = self._model.get_sentence_embedding_dimension() or 0
            if self._dimension == 0:
                test_embedding = self._model.encode(["test"])
                self._dimension = test_embedding.shape[1]

            logger.info(f"Embedding model loaded: {name} (dim={self._dimension})")
        except Exception as e:
            raise EmbeddingError(f"Failed to load model '{name}': {e}") from e

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """
        Generate embeddings for a list of documents.

        Args:
            texts: List of text strings to embed.
            batch_size: Batch size for encoding.

        Returns:
            List of embedding vectors.
        """
        self._ensure_model_loaded()

        if not texts:
            return []

        try:
            embeddings = self._model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=self._normalize,
                show_progress_bar=len(texts) > 100,
            )
            return embeddings.tolist()
        except Exception as e:
            raise EmbeddingError(f"Failed to embed {len(texts)} documents: {e}") from e

    def embed_query(self, text: str) -> list[float]:
        """
        Generate an embedding for a single query.

        Args:
            text: Query text.

        Returns:
            Embedding vector.
        """
        self._ensure_model_loaded()

        try:
            embedding = self._model.encode(
                [text],
                normalize_embeddings=self._normalize,
            )
            return embedding[0].tolist()
        except Exception as e:
            raise EmbeddingError(f"Failed to embed query: {e}") from e

    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of the embedding vectors.

        Returns:
            Embedding vector dimension.
        """
        self._ensure_model_loaded()
        return self._dimension

    @property
    def model_loaded(self) -> bool:
        """
        Return whether a model is currently loaded.

        Returns:
            True if a model has been loaded, False otherwise.
        """
        return self._model is not None

    @property
    def model_name(self) -> str:
        """
        Return the name or path of the embedding model.

        Returns:
            Model name or local path string.
        """
        return self._model_name

    def _ensure_model_loaded(self) -> None:
        """
        Load the model if not already loaded.
        """
        if not self.model_loaded:
            self.load_model()
