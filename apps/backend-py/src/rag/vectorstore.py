"""
ChromaDB vector store wrapper for document embedding storage and retrieval.
"""

import os
import threading

import chromadb
from chromadb.config import Settings

from config import resolve_path
from src.handlers.error_handler import VectorStoreError
from src.rag.chunker import Chunk
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Chroma fails when several threads open a store at the same moment
_OPEN_LOCK = threading.Lock()


def _chroma_settings() -> Settings:
    """
    Build Chroma client settings with anonymous telemetry disabled.

    Also sets ``ANONYMIZED_TELEMETRY=False`` in the process environment so
    Chroma helpers that read the env var stay consistent with Settings.

    Returns:
        Chroma ``Settings`` with ``anonymized_telemetry=False``.
    """
    os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
    return Settings(anonymized_telemetry=False)


class ChromaVectorStore:
    """
    Persistent vector store using ChromaDB.

    Stores document chunk embeddings locally in data/embeddings/chroma/.
    All data stays on disk -- survives application restarts.
    Anonymous telemetry is disabled for every client created by this wrapper.
    """

    def __init__(
        self,
        persist_directory: str = "data/embeddings/chroma",
        collection_name: str = "default",
    ):
        """
        Initialize the ChromaDB vector store.

        Args:
            persist_directory: Directory for persistent storage.
            collection_name: Name of the default collection.
        """
        persist_path = resolve_path(persist_directory)
        persist_path.mkdir(parents=True, exist_ok=True)

        with _OPEN_LOCK:
            self._client = chromadb.PersistentClient(
                path=str(persist_path),
                settings=_chroma_settings(),
            )
        self._collection_name = collection_name
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self._revision = 0
        logger.info(f"ChromaDB initialized: {persist_directory} (collection: {collection_name})")

    @property
    def collection_name(self) -> str:
        """
        Name of the current collection.
        """
        return self._collection_name

    @property
    def keyword_index_version(self) -> tuple[str, int, int]:
        """
        Identify the current collection contents for a cached keyword index.

        Returns:
            Collection name, a counter bumped by every change here, and the number of chunks, which also
            shows changes by another program with the same folder open.
        """
        return (self._collection_name, self._revision, self._collection.count())

    def create_collection(self, name: str) -> None:
        """
        Create a new collection.

        Args:
            name: Collection name.
        """
        try:
            self._client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"Collection created: {name}")
        except Exception as e:
            raise VectorStoreError("create_collection", str(e)) from e

    def switch_collection(self, name: str) -> None:
        """
        Switch to a different collection.

        Args:
            name: Collection name to switch to.
        """
        self._collection = self._client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )
        self._collection_name = name
        self._revision += 1
        logger.info(f"Switched to collection: {name}")

    def list_collections(self) -> list[str]:
        """
        List all collection names.

        Returns:
            List of collection names.
        """
        collections = self._client.list_collections()
        return [c.name for c in collections]

    def delete_collection(self, name: str) -> None:
        """
        Delete a collection and all its data.

        Args:
            name: Collection name to delete.
        """
        try:
            self._client.delete_collection(name=name)
            logger.info(f"Collection deleted: {name}")
            # If we deleted the active collection, switch to default
            if name == self._collection_name:
                self._collection = self._client.get_or_create_collection(
                    name="default",
                    metadata={"hnsw:space": "cosine"},
                )
                self._collection_name = "default"
            self._revision += 1
        except Exception as e:
            raise VectorStoreError("delete_collection", str(e)) from e

    def add_documents(
        self,
        chunks: list[Chunk],
        embeddings: list[list[float]],
    ) -> None:
        """
        Add document chunks with their embeddings to the store.

        Args:
            chunks: List of Chunk objects.
            embeddings: List of embedding vectors (same length as chunks).
        """
        if len(chunks) != len(embeddings):
            raise VectorStoreError(
                "add_documents",
                f"Mismatch: {len(chunks)} chunks vs {len(embeddings)} embeddings",
            )

        if not chunks:
            return

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = []
        for chunk in chunks:
            meta = {**chunk.metadata}
            meta["document_id"] = chunk.document_id
            meta["chunk_id"] = chunk.chunk_id
            meta["chunk_index"] = chunk.chunk_index
            # ChromaDB requires string/int/float/bool values
            metadatas.append({k: v for k, v in meta.items() if isinstance(v, (str, int, float, bool))})

        try:
            self._revision += 1
            # Chroma refuses more than a few thousand chunks in one call
            size = self._client.get_max_batch_size()
            for start in range(0, len(ids), size):
                part = slice(start, start + size)
                self._collection.upsert(
                    ids=ids[part],
                    documents=documents[part],
                    embeddings=embeddings[part],
                    metadatas=metadatas[part],
                )
            logger.info(f"Added {len(chunks)} chunks to collection '{self._collection_name}'")
        except Exception as e:
            raise VectorStoreError("add_documents", str(e)) from e

    def query(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        where_filter: dict | None = None,
    ) -> dict:
        """
        Search for similar documents.

        Args:
            query_embedding: Query vector.
            n_results: Number of results.
            where_filter: Optional ChromaDB metadata filter.

        Returns:
            Dict with documents, distances, metadatas, and ids.
        """
        try:
            kwargs = {
                "query_embeddings": [query_embedding],
                "n_results": min(n_results, self._collection.count() or 1),
            }
            if where_filter:
                kwargs["where"] = where_filter

            results = self._collection.query(**kwargs)

            # Flatten from batch format (ChromaDB returns nested lists)
            return {
                "documents": results["documents"][0] if results["documents"] else [],
                "distances": results["distances"][0] if results["distances"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else [],
                "ids": results["ids"][0] if results["ids"] else [],
            }
        except Exception as e:
            raise VectorStoreError("query", str(e)) from e

    def get_collection_stats(self) -> dict:
        """
        Get statistics about the current collection.

        Returns:
            Dict with collection info.
        """
        return {
            "collection_name": self._collection_name,
            "document_count": self._collection.count(),
            "all_collections": self.list_collections(),
        }

    def list_documents(self) -> list[dict]:
        """
        List unique documents in the current collection with metadata.

        Returns:
            List of dicts with keys: document_id, filename, chunk_count, file_type, document_type and
            document_type_by ("model", "user" or None).
            Sorted by filename.
        """
        try:
            result = self._collection.get(include=["metadatas"])
            if not result["metadatas"]:
                return []

            docs: dict[str, dict] = {}
            for meta in result["metadatas"]:
                doc_id = meta.get("document_id", "unknown")
                if doc_id not in docs:
                    docs[doc_id] = {
                        "document_id": doc_id,
                        "filename": meta.get("filename", meta.get("source", "unknown")),
                        "file_type": meta.get("file_type", "unknown"),
                        "chunk_count": 0,
                        "document_type": meta.get("document_type", "unknown"),
                        "document_type_by": meta.get("document_type_by"),
                    }
                docs[doc_id]["chunk_count"] += 1

            return sorted(docs.values(), key=lambda d: d["filename"])
        except Exception as e:
            raise VectorStoreError("list_documents", str(e)) from e

    def document_metadata(self, document_id: str) -> dict:
        """
        Read the metadata of one stored document.

        Args:
            document_id: The document_id metadata value to match.

        Returns:
            Metadata of one of its chunks, or an empty dict if it is not stored.
        """
        try:
            found = self._collection.get(where={"document_id": document_id}, limit=1, include=["metadatas"])
            return dict(found["metadatas"][0]) if found["metadatas"] else {}
        except Exception as e:
            raise VectorStoreError("document_metadata", str(e)) from e

    def update_document_metadata(self, document_id: str, values: dict[str, str]) -> int:
        """
        Set metadata values on every chunk of a document. Its other metadata stays.

        Args:
            document_id: The document_id metadata value to match.
            values: Names and new values.

        Returns:
            Number of chunks changed.
        """
        try:
            ids = self._collection.get(where={"document_id": document_id}, include=[])["ids"]
            size = self._client.get_max_batch_size()
            for start in range(0, len(ids), size):
                part = ids[start : start + size]
                self._collection.update(ids=part, metadatas=[dict(values) for _ in part])
            if ids:
                self._revision += 1
            return len(ids)
        except Exception as e:
            raise VectorStoreError("update_document_metadata", str(e)) from e

    def document_strategies(self, name: str) -> dict[str, set[str]]:
        """
        Say how the documents of any collection were cut into chunks, without switching to it.

        Args:
            name: Name of an existing collection.

        Returns:
            Chunking strategies by document id.
        """
        try:
            strategies: dict[str, set[str]] = {}
            for meta in self._client.get_collection(name).get(include=["metadatas"])["metadatas"] or []:
                strategies.setdefault(meta.get("document_id", "unknown"), set()).add(meta.get("strategy", "unknown"))
            return strategies
        except Exception as e:
            raise VectorStoreError("document_strategies", str(e)) from e

    def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all chunks belonging to a specific document.

        Args:
            document_id: The document_id metadata value to match.

        Returns:
            Number of chunks deleted.
        """
        try:
            result = self._collection.get(
                where={"document_id": document_id},
                include=[],
            )
            ids = result["ids"]
            if ids:
                self._collection.delete(ids=ids)
                self._revision += 1
                logger.info(f"Deleted {len(ids)} chunks for document {document_id}")
            return len(ids)
        except Exception as e:
            raise VectorStoreError("delete_by_document_id", str(e)) from e

    def delete_documents(self, doc_ids: list[str]) -> None:
        """
        Delete specific documents by ID.

        Args:
            doc_ids: List of chunk IDs to delete.
        """
        try:
            self._collection.delete(ids=doc_ids)
            self._revision += 1
            logger.info(f"Deleted {len(doc_ids)} documents")
        except Exception as e:
            raise VectorStoreError("delete_documents", str(e)) from e

    def get_index_chunks(self, document_id: str | None = None) -> list[Chunk]:
        """
        Read every chunk of the current collection, for the keyword index and for summaries.

        Args:
            document_id: Read only this document.

        Returns:
            Chunks with their stored metadata, document by document and in reading order.
        """
        try:
            where = {"document_id": document_id} if document_id else None
            result = self._collection.get(where=where, include=["documents", "metadatas"])
        except Exception as e:
            raise VectorStoreError("get_index_chunks", str(e)) from e

        chunks: list[Chunk] = []
        for chroma_id, content, metadata in zip(
            result.get("ids") or [],
            result.get("documents") or [],
            result.get("metadatas") or [],
            strict=True,
        ):
            meta = dict(metadata or {})
            chunks.append(
                Chunk(
                    content=content or "",
                    metadata=meta,
                    document_id=str(meta.get("document_id", "")),
                    chunk_id=str(meta.get("chunk_id") or chroma_id),
                    chunk_index=int(meta.get("chunk_index", 0)),
                )
            )
        return sorted(chunks, key=lambda chunk: (chunk.document_id, chunk.chunk_index))
