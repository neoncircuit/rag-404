"""
Tests for MLflow integration within the RAG pipeline.

Verifies that MLflowClient methods are called with correct
params and metrics when enabled, and that the pipeline works
normally when disabled.
"""

from unittest.mock import MagicMock, patch

import pytest

from src.rag.chunker import Chunk
from src.rag.pipeline import RAGPipeline
from src.utils.mlflow_client import MLflowClient


@pytest.fixture
def mock_llm():
    """
    Mock LLM client.
    """
    client = MagicMock()
    client.model_name = "test-model"
    client.model_loaded = True
    client.context_size = 4096
    client.generate.return_value = "Test answer."
    client.count_tokens.return_value = 5
    client.generate_stream.return_value = iter(["Test ", "stream"])
    return client


@pytest.fixture
def mock_embedding():
    """
    Mock embedding client.
    """
    client = MagicMock()
    client.model_name = "test-embedding"
    client.embed_documents.return_value = [[0.1] * 384] * 3
    return client


@pytest.fixture
def mock_mlflow():
    """
    Mock MLflow client that tracks all calls.
    """
    client = MLflowClient(enabled=False)
    client._enabled = True
    client._connected = True
    client._mlflow = MagicMock()
    client.log_params = MagicMock()
    client.log_metrics = MagicMock()
    client.start_run = MagicMock()
    return client


class TestPipelineMLflowQuery:
    """
    Tests for MLflow logging in query() method.
    """

    def test_query_logs_params_when_enabled(
        self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock
    ) -> None:
        """
        query() logs parameters to MLflow when enabled.
        """
        mock_mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
        mock_mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)

        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        with patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[]):
            pipeline.query("test question")

        mock_mlflow.log_params.assert_called()
        call_args = mock_mlflow.log_params.call_args[0][0]
        assert call_args["model"] == "test-model"
        assert call_args["temperature"] == 0.2
        assert "chunk_strategy" in call_args

    def test_query_logs_metrics_when_enabled(
        self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock
    ) -> None:
        """
        query() logs metrics to MLflow when enabled.
        """
        mock_mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
        mock_mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)

        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        mock_result = MagicMock()
        mock_result.score = 0.85
        mock_result.content = "test chunk"

        with (
            patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[mock_result]) as _,
            patch.object(pipeline._retriever, "format_context", return_value="context") as _,
        ):
            pipeline.query("test question")

        # Should log retrieval scores and final metrics
        assert mock_mlflow.log_metrics.call_count >= 2

    def test_query_no_error_when_mlflow_disabled(self, mock_llm: MagicMock, mock_embedding: MagicMock) -> None:
        """
        query() works normally when MLflow is disabled.
        """
        mlflow_off = MLflowClient(enabled=False)
        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mlflow_off,
        )

        with patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[]):
            response = pipeline.query("test question")
        assert response is not None


class TestPipelineMLflowIngest:
    """
    Tests for MLflow logging in ingest() method.
    """

    def test_ingest_logs_params_and_metrics(
        self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock
    ) -> None:
        """
        ingest() logs chunk params and ingestion metrics.
        """
        mock_mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
        mock_mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)

        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        with patch.object(pipeline._loader, "load", return_value=[]):
            pipeline.ingest("test.txt")

        mock_mlflow.log_params.assert_called()
        params = mock_mlflow.log_params.call_args[0][0]
        assert "chunk_size" in params
        assert "chunk_strategy" in params

        mock_mlflow.log_metrics.assert_called()

    def test_ingest_no_error_when_mlflow_disabled(self, mock_llm: MagicMock, mock_embedding: MagicMock) -> None:
        """
        ingest() works normally when MLflow is disabled.
        """
        mlflow_off = MLflowClient(enabled=False)
        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mlflow_off,
        )

        with patch.object(pipeline._loader, "load", return_value=[]):
            result = pipeline.ingest("test.txt")
        assert result is not None


class TestPipelineMLflowSummarize:
    """
    Tests for MLflow logging in summarize_document() method.
    """

    def test_summarize_logs_params(
        self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock
    ) -> None:
        """
        summarize_document() logs batch params.
        """
        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        mock_chunks = [Chunk(content="chunk one"), Chunk(content="chunk two")]
        with (
            patch.object(pipeline._vectorstore, "get_index_chunks", return_value=mock_chunks) as _,
            patch.object(pipeline._template, "format_summarize_chunk", return_value="prompt") as _,
            patch.object(pipeline._template, "format_summarize_final", return_value="final") as _,
        ):
            list(pipeline.summarize_document())

        mock_mlflow.log_params.assert_called()
        params = mock_mlflow.log_params.call_args[0][0]
        assert params["document_id"] == "all"
        assert mock_mlflow.log_metrics.call_args[0][0]["total_chunks"] == 2

    def test_summarize_no_error_when_mlflow_disabled(self, mock_llm: MagicMock, mock_embedding: MagicMock) -> None:
        """
        summarize_document() works normally when MLflow is disabled.
        """
        mlflow_off = MLflowClient(enabled=False)
        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mlflow_off,
        )

        with patch.object(pipeline._vectorstore, "get_index_chunks", return_value=[]):
            results = list(pipeline.summarize_document())
        assert len(results) > 0

    def test_summarize_starts_run(self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock) -> None:
        """
        summarize_document() opens an active MLflow run before logging.
        """
        mock_mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
        mock_mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)

        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        mock_chunks = [Chunk(content="chunk one"), Chunk(content="chunk two")]
        with (
            patch.object(pipeline._vectorstore, "get_index_chunks", return_value=mock_chunks) as _,
            patch.object(pipeline._template, "format_summarize_chunk", return_value="prompt") as _,
            patch.object(pipeline._template, "format_summarize_final", return_value="final") as _,
        ):
            list(pipeline.summarize_document())

        mock_mlflow.start_run.assert_called_once_with("summarize_document")
        mock_mlflow.log_params.assert_called()
        mock_mlflow.log_metrics.assert_called()


class TestPipelineMLflowQueryStream:
    """
    Tests for MLflow logging in query_stream() method.
    """

    def test_query_stream_starts_run(
        self, mock_llm: MagicMock, mock_embedding: MagicMock, mock_mlflow: MagicMock
    ) -> None:
        """
        query_stream() opens an active MLflow run before logging.
        """
        mock_mlflow.start_run.return_value.__enter__ = MagicMock(return_value=None)
        mock_mlflow.start_run.return_value.__exit__ = MagicMock(return_value=False)

        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mock_mlflow,
        )

        mock_result = MagicMock()
        mock_result.score = 0.85
        mock_result.content = "test chunk"

        with (
            patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[mock_result]) as _,
            patch.object(pipeline._retriever, "format_context", return_value="context") as _,
        ):
            chunks = list(pipeline.query_stream("test question"))

        assert len(chunks) > 0
        mock_mlflow.start_run.assert_called_once_with("query_stream")
        mock_mlflow.log_params.assert_called()
        mock_mlflow.log_metrics.assert_called()

    def test_query_stream_no_error_when_mlflow_disabled(self, mock_llm: MagicMock, mock_embedding: MagicMock) -> None:
        """
        query_stream() works normally when MLflow is disabled.
        """
        mlflow_off = MLflowClient(enabled=False)
        pipeline = RAGPipeline(
            llm_client=mock_llm,
            embedding_client=mock_embedding,
            mlflow_client=mlflow_off,
        )

        with patch.object(pipeline._retriever, "retrieve_with_threshold", return_value=[]):
            chunks = list(pipeline.query_stream("test question"))
        assert len(chunks) > 0
