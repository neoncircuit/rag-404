"""
Tests for the BM25 retriever and RRF fusion module.
"""

from src.rag.bm25_retriever import BM25Retriever, fuse_rrf
from src.rag.chunker import Chunk
from src.rag.retriever import RetrievalResult


def _make_chunk(text: str, doc_id: str = "doc1", idx: int = 0) -> Chunk:
    """Create a Chunk with a deterministic chunk_id."""
    return Chunk(
        content=text,
        document_id=doc_id,
        chunk_id=f"{doc_id}_c{idx}",
        chunk_index=idx,
    )


def _make_result(chunk: Chunk, score: float) -> RetrievalResult:
    """Create a RetrievalResult."""
    return RetrievalResult(chunk=chunk, score=score)


class TestBM25Retriever:
    """Tests for BM25Retriever indexing and retrieval."""

    def test_add_and_retrieve(self) -> None:
        """Basic BM25 search returns relevant results."""
        bm25 = BM25Retriever()
        bm25.add_documents(
            [
                _make_chunk("HIPAA privacy rules protect patient data.", "doc1", 0),
                _make_chunk("Kubernetes pods manage container workloads.", "doc2", 0),
                _make_chunk("Patient diagnosis requires clinical evaluation.", "doc3", 0),
            ]
        )
        results = bm25.retrieve("HIPAA patient privacy", n_results=2)
        assert len(results) <= 2
        assert "HIPAA" in results[0].chunk.content or "patient" in results[0].chunk.content

    def test_exact_match_preferred(self) -> None:
        """BM25 ranks exact term matches higher than semantic matches."""
        bm25 = BM25Retriever()
        bm25.add_documents(
            [
                _make_chunk("Error code PROD-SKU-7842X occurred.", "doc1", 0),
                _make_chunk("Product SKU numbering system overview.", "doc2", 0),
            ]
        )
        results = bm25.retrieve("PROD-SKU-7842X", n_results=2)
        assert "PROD-SKU-7842X" in results[0].chunk.content

    def test_empty_corpus(self) -> None:
        """Empty index returns empty results."""
        bm25 = BM25Retriever()
        results = bm25.retrieve("test query")
        assert results == []

    def test_scores_normalized(self) -> None:
        """Scores are normalized to 0-1 range."""
        bm25 = BM25Retriever()
        bm25.add_documents(
            [
                _make_chunk("Python is a programming language.", "doc1", 0),
                _make_chunk("Python snakes are non-venomous.", "doc2", 0),
            ]
        )
        results = bm25.retrieve("Python", n_results=2)
        for r in results:
            assert 0.0 <= r.score <= 1.0

    def test_tokenizer(self) -> None:
        """Tokenizer produces lowercase alphanumeric tokens."""
        tokens = BM25Retriever._tokenize("Hello, World! Foo-Bar 123")
        assert tokens == ["hello", "world", "foo", "bar", "123"]


class TestFuseRRF:
    """Tests for the fuse_rrf() RRF fusion function."""

    def _chunks(self) -> list[Chunk]:
        return [
            _make_chunk("Chunk A", "doc1", 0),
            _make_chunk("Chunk B", "doc1", 1),
            _make_chunk("Chunk C", "doc2", 0),
        ]

    def test_fusion_combines_both_lists(self) -> None:
        """Results from both retrievers appear in fused output."""
        chunks = self._chunks()
        dense = [
            _make_result(chunks[0], 0.9),
            _make_result(chunks[1], 0.7),
        ]
        sparse = [
            _make_result(chunks[2], 1.0),
            _make_result(chunks[0], 0.8),
        ]
        fused = fuse_rrf(dense, sparse)
        ids = {r.chunk.chunk_id for r in fused}
        assert ids == {"doc1_c0", "doc1_c1", "doc2_c0"}

    def test_top_n_limits_results(self) -> None:
        """top_n parameter limits output size."""
        chunks = self._chunks()
        dense = [_make_result(chunks[0], 0.9)]
        sparse = [_make_result(chunks[1], 1.0), _make_result(chunks[2], 0.8)]
        fused = fuse_rrf(dense, sparse, top_n=2)
        assert len(fused) == 2

    def test_shared_chunk_gets_boosted_score(self) -> None:
        """A chunk appearing in both lists gets a higher RRF score."""
        chunks = self._chunks()
        dense = [_make_result(chunks[0], 0.9), _make_result(chunks[1], 0.7)]
        sparse = [_make_result(chunks[0], 1.0), _make_result(chunks[2], 0.8)]
        fused = fuse_rrf(dense, sparse)
        assert fused[0].chunk.chunk_id == "doc1_c0"

    def test_empty_lists(self) -> None:
        """Empty input lists produce empty output."""
        assert fuse_rrf([], []) == []

    def test_rrf_formula(self) -> None:
        """Verify RRF formula: dense_weight/(k+rank) + sparse_weight/(k+rank)."""
        chunks = self._chunks()
        dense = [_make_result(chunks[0], 0.9)]
        sparse = [_make_result(chunks[0], 1.0)]
        fused = fuse_rrf(dense, sparse, k=60, dense_weight=0.5, sparse_weight=0.5)
        expected = 0.5 / 61 + 0.5 / 61
        assert abs(fused[0].score - expected) < 1e-6
