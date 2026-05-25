"""
SQLite-based caching for embeddings and LLM responses.
"""

import hashlib
import json
import sqlite3
from pathlib import Path

from src.utils.logger import get_logger

logger = get_logger(__name__)


class EmbeddingCache:
    """
    Persistent cache for embedding vectors using SQLite.

    Avoids recomputing embeddings for previously seen text.
    """

    def __init__(self, cache_dir: str = "data/cache"):
        """
        Initialize the embedding cache.

        Args:
            cache_dir: Directory for the cache database.
        """
        cache_path = Path(cache_dir)
        cache_path.mkdir(parents=True, exist_ok=True)
        self._db_path = str(cache_path / "embedding_cache.db")
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    key TEXT PRIMARY KEY,
                    embedding TEXT NOT NULL,
                    model_name TEXT NOT NULL
                )
            """)

    @staticmethod
    def _make_key(text: str, model_name: str) -> str:
        return hashlib.sha256(f"{model_name}:{text}".encode()).hexdigest()

    def get(self, text: str, model_name: str) -> list[float] | None:
        """
        Retrieve a cached embedding.

        Args:
            text: The original text.
            model_name: The embedding model used.

        Returns:
            Cached embedding vector, or None if not found.
        """
        key = self._make_key(text, model_name)
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                "SELECT embedding FROM embeddings WHERE key = ?", (key,)
            ).fetchone()

        if row:
            return json.loads(row[0])
        return None

    def set(self, text: str, model_name: str, embedding: list[float]) -> None:
        """
        Cache an embedding.

        Args:
            text: The original text.
            model_name: The embedding model used.
            embedding: The embedding vector.
        """
        key = self._make_key(text, model_name)
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO embeddings (key, embedding, model_name) VALUES (?, ?, ?)",
                (key, json.dumps(embedding), model_name),
            )

    def clear(self) -> None:
        """
        Clear all cached embeddings.

        Returns:
            None.
        """
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("DELETE FROM embeddings")
        logger.info("Embedding cache cleared")

    def size(self) -> int:
        """
        Get number of cached entries.

        Returns:
            Number of cached embedding entries.
        """
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()
        return row[0] if row else 0


class ResponseCache:
    """
    Persistent cache for LLM generation responses using SQLite.

    Useful during development to avoid rerunning expensive generations.
    """

    def __init__(self, cache_dir: str = "data/cache"):
        """
        Initialize the response cache.

        Args:
            cache_dir: Directory for the cache database.
        """
        cache_path = Path(cache_dir)
        cache_path.mkdir(parents=True, exist_ok=True)
        self._db_path = str(cache_path / "response_cache.db")
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS responses (
                    key TEXT PRIMARY KEY,
                    response TEXT NOT NULL,
                    model_name TEXT,
                    temperature REAL
                )
            """)

    @staticmethod
    def _make_key(prompt: str, model_name: str, temperature: float) -> str:
        content = f"{model_name}:{temperature}:{prompt}"
        return hashlib.sha256(content.encode()).hexdigest()

    def get(
        self, prompt: str, model_name: str = "", temperature: float = 0.7
    ) -> str | None:
        """
        Retrieve a cached response.

        Args:
            prompt: The full prompt sent to the LLM.
            model_name: Model identifier.
            temperature: Generation temperature.

        Returns:
            Cached response text, or None.
        """
        key = self._make_key(prompt, model_name, temperature)
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                "SELECT response FROM responses WHERE key = ?", (key,)
            ).fetchone()

        if row:
            return row[0]
        return None

    def set(
        self,
        prompt: str,
        response: str,
        model_name: str = "",
        temperature: float = 0.7,
    ) -> None:
        """
        Cache a response.

        Args:
            prompt: The full prompt.
            response: The LLM's response.
            model_name: Model identifier.
            temperature: Generation temperature.
        """
        key = self._make_key(prompt, model_name, temperature)
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO responses (key, response, model_name, temperature) VALUES (?, ?, ?, ?)",
                (key, response, model_name, temperature),
            )

    def clear(self) -> None:
        """
        Clear all cached responses.

        Returns:
            None.
        """
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("DELETE FROM responses")
        logger.info("Response cache cleared")

    def size(self) -> int:
        """
        Get number of cached entries.

        Returns:
            Number of cached response entries.
        """
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM responses").fetchone()
        return row[0] if row else 0
