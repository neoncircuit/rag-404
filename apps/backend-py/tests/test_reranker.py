"""
Tests for the cross-encoder reranker module.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.rag.chunker import Chunk
from src.rag.reranker import CrossEncoderReranker
from src.rag.retriever import RetrievalResult


def _make_result(text: str, score: float) -> RetrievalResult:
    """Create a RetrievalResult with a chunk containing the given text."""
    chunk = Chunk(content=text, document_id="test", chunk_index=0)
    return RetrievalResult(chunk=chunk, score=score)


@pytest.fixture
def sample_results() -> list[RetrievalResult]:
    """Five retrieval results with descending bi-encoder scores."""
    return [
        _make_result("First document about cats.", 0.9),
        _make_result("Second document about dogs.", 0.8),
        _make_result("Third document about birds.", 0.7),
        _make_result("Fourth document about fish.", 0.6),
        _make_result("Fifth document about reptiles.", 0.5),
    ]


@pytest.fixture
def disabled_reranker() -> CrossEncoderReranker:
    """Reranker with enabled=False."""
    return CrossEncoderReranker(config={"enabled": False})


@pytest.fixture
def enabled_reranker() -> CrossEncoderReranker:
    """Reranker with enabled=True (model mocked)."""
    return CrossEncoderReranker(
        config={
            "enabled": True,
            "model": "mock-model",
            "max_candidates": 20,
            "model_cache_dir": "/tmp/mock",
        }
    )


class TestCrossEncoderReranker:
    """Tests for CrossEncoderReranker.rerank()."""

    @patch("src.rag.reranker.CrossEncoderReranker._load_model")
    def test_explicit_call_reranks_when_config_default_is_off(
        self, mock_load: MagicMock, disabled_reranker: CrossEncoderReranker, sample_results: list
    ) -> None:
        """The pipeline decides whether to rerank, so use_reranking=True must work with the config off."""
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.1, 0.2, 0.5, 0.8, 0.9]
        disabled_reranker._model = mock_model
        result = disabled_reranker.rerank("query", sample_results)
        assert result[0].chunk == sample_results[4].chunk
        assert result[0].score == 0.9

    def test_empty_results(self, enabled_reranker: CrossEncoderReranker) -> None:
        """Empty results list returns empty list."""
        result = enabled_reranker.rerank("query", [])
        assert result == []

    @patch("src.rag.reranker.CrossEncoderReranker._load_model")
    def test_rerank_reorders_results(
        self, mock_load: MagicMock, enabled_reranker: CrossEncoderReranker, sample_results: list
    ) -> None:
        """Cross-encoder scores override bi-encoder ordering."""
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.1, 0.2, 0.5, 0.8, 0.9]
        enabled_reranker._model = mock_model

        result = enabled_reranker.rerank("cats", sample_results)
        assert len(result) == 5
        # Last bi-encoder result should now be first (highest cross-encoder score)
        assert result[0].chunk.content == "Fifth document about reptiles."
        assert result[0].score == 0.9

    @patch("src.rag.reranker.CrossEncoderReranker._load_model")
    def test_rerank_limits_to_top_n(
        self, mock_load: MagicMock, enabled_reranker: CrossEncoderReranker, sample_results: list
    ) -> None:
        """Only top_n results returned after reranking."""
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.9, 0.8, 0.7, 0.6, 0.5]
        enabled_reranker._model = mock_model

        result = enabled_reranker.rerank("query", sample_results, top_n=3)
        assert len(result) == 3

    @patch("src.rag.reranker.CrossEncoderReranker._load_model")
    def test_max_candidates_limits_input(self, mock_load: MagicMock, sample_results: list) -> None:
        """More than max_candidates results are truncated before scoring."""
        reranker = CrossEncoderReranker(
            config={
                "enabled": True,
                "model": "mock",
                "max_candidates": 2,
                "model_cache_dir": "/tmp/mock",
            }
        )
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.5, 0.9]
        reranker._model = mock_model

        reranker.rerank("query", sample_results)
        # Only 2 candidates scored, predict called with 2 pairs
        assert mock_model.predict.call_count == 1
        pairs = mock_model.predict.call_args[0][0]
        assert len(pairs) == 2

    def test_model_load_failure_fallback(self, sample_results: list) -> None:
        """Model load failure returns original results unchanged."""
        reranker = CrossEncoderReranker(
            config={
                "enabled": True,
                "model": "nonexistent-model",
                "max_candidates": 20,
                "model_cache_dir": "/tmp/nonexistent",
            }
        )
        reranker._model = None
        result = reranker.rerank("query", sample_results)
        assert result == sample_results

    def test_enabled_property(self) -> None:
        """Enabled property reflects config."""
        enabled = CrossEncoderReranker(config={"enabled": True})
        disabled = CrossEncoderReranker(config={"enabled": False})
        assert enabled.enabled is True
        assert disabled.enabled is False
