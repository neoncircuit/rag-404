"""
Tests for MLflow connectivity client.

All tests use mocks — no real MLflow server required.
"""

import os
from unittest.mock import MagicMock, patch

from src.utils.mlflow_client import MLflowClient, _NoOpContext


class TestMLflowClientInit:
    """
    Tests for MLflowClient initialization and configuration.
    """

    def test_default_values(self) -> None:
        """
        Client uses defaults when no arguments provided.
        """
        client = MLflowClient()
        assert client.tracking_uri == "http://localhost:5000"
        assert client.experiment_name == "rag-404"
        assert client.enabled is False

    def test_custom_values(self) -> None:
        """
        Client accepts custom configuration values.
        """
        with patch.dict(os.environ, {}, clear=True):
            client = MLflowClient(
                tracking_uri="http://custom:6000",
                experiment_name="test-exp",
                enabled=False,
            )
            assert client.tracking_uri == "http://custom:6000"
            assert client.experiment_name == "test-exp"

    def test_env_var_overrides_tracking_uri(self) -> None:
        """
        MLFLOW_TRACKING_URI env var takes precedence over constructor arg.
        """
        with patch.dict(os.environ, {"MLFLOW_TRACKING_URI": "http://env:7000"}):
            client = MLflowClient(tracking_uri="http://ignored:5000")
            assert client.tracking_uri == "http://env:7000"

    def test_from_config(self) -> None:
        """
        from_config creates client from config dict.
        """
        config = {
            "tracking_uri": "http://config:8000",
            "experiment_name": "config-exp",
            "enabled": False,
        }
        with patch.dict(os.environ, {}, clear=True):
            client = MLflowClient.from_config(config)
            assert client.tracking_uri == "http://config:8000"
            assert client.experiment_name == "config-exp"
            assert client.enabled is False

    def test_from_config_defaults(self) -> None:
        """
        from_config handles missing keys gracefully.
        """
        client = MLflowClient.from_config({})
        assert client.tracking_uri == "http://localhost:5000"
        assert client.experiment_name == "rag-404"

    @patch("src.utils.mlflow_client.logger")
    def test_enabled_but_mlflow_not_importable(self, mock_logger: MagicMock) -> None:
        """
        Client logs warning when mlflow is not installed but enabled=True.
        """
        with patch.dict("sys.modules", {"mlflow": None}):
            client = MLflowClient(enabled=True)
            assert client.enabled is False
            mock_logger.warning.assert_called()


class TestMLflowClientConnection:
    """
    Tests for connectivity checking.
    """

    def test_test_connection_no_mlflow(self) -> None:
        """
        test_connection returns False when mlflow not loaded.
        """
        client = MLflowClient(enabled=False)
        assert client.test_connection() is False

    @patch("src.utils.mlflow_client.logger")
    def test_initialize_success(self, mock_logger: MagicMock) -> None:
        """
        Successful connection sets enabled=True and logs info.
        """
        mock_mlflow = MagicMock()
        mock_mlflow.search_experiments.return_value = [MagicMock()]

        with patch.dict("sys.modules", {"mlflow": mock_mlflow}):
            client = MLflowClient(enabled=True)
            assert client.enabled is True
            mock_mlflow.set_tracking_uri.assert_called_once_with("http://localhost:5000")
            mock_mlflow.set_experiment.assert_called_once_with("rag-404")

    @patch("src.utils.mlflow_client.logger")
    def test_initialize_server_unreachable(self, mock_logger: MagicMock) -> None:
        """
        Unreachable server leaves enabled=False and logs warning.
        """
        mock_mlflow = MagicMock()
        mock_mlflow.search_experiments.side_effect = Exception("Connection refused")

        with patch.dict("sys.modules", {"mlflow": mock_mlflow}):
            client = MLflowClient(enabled=True)
            assert client.enabled is False


class TestMLflowClientLogging:
    """
    Tests for logging methods (no-op when disabled).
    """

    def test_start_run_disabled(self) -> None:
        """
        start_run returns no-op context when disabled.
        """
        client = MLflowClient(enabled=False)
        ctx = client.start_run("test-run")
        assert isinstance(ctx, _NoOpContext)

    def test_log_params_disabled(self) -> None:
        """
        log_params does nothing when disabled.
        """
        client = MLflowClient(enabled=False)
        client.log_params({"key": "value"})  # should not raise

    def test_log_metrics_disabled(self) -> None:
        """
        log_metrics does nothing when disabled.
        """
        client = MLflowClient(enabled=False)
        client.log_metrics({"accuracy": 0.95})  # should not raise

    def test_start_run_enabled(self) -> None:
        """
        start_run delegates to mlflow when enabled.
        """
        mock_mlflow = MagicMock()
        mock_mlflow.search_experiments.return_value = [MagicMock()]
        mock_mlflow.start_run.return_value = MagicMock()

        with patch.dict("sys.modules", {"mlflow": mock_mlflow}):
            client = MLflowClient(enabled=True)
            client.start_run("test-run")
            mock_mlflow.start_run.assert_called_once_with(run_name="test-run")

    def test_log_params_enabled(self) -> None:
        """
        log_params delegates to mlflow when enabled.
        """
        mock_mlflow = MagicMock()
        mock_mlflow.search_experiments.return_value = [MagicMock()]

        with patch.dict("sys.modules", {"mlflow": mock_mlflow}):
            client = MLflowClient(enabled=True)
            client.log_params({"model": "mistral", "temperature": 0.7})
            mock_mlflow.log_params.assert_called_once()

    def test_log_metrics_enabled(self) -> None:
        """
        log_metrics delegates to mlflow when enabled.
        """
        mock_mlflow = MagicMock()
        mock_mlflow.search_experiments.return_value = [MagicMock()]

        with patch.dict("sys.modules", {"mlflow": mock_mlflow}):
            client = MLflowClient(enabled=True)
            client.log_metrics({"accuracy": 0.95}, step=1)
            mock_mlflow.log_metrics.assert_called_once_with({"accuracy": 0.95}, step=1)


class TestNoOpContext:
    """
    Tests for the _NoOpContext manager.
    """

    def test_context_manager_protocol(self) -> None:
        """
        _NoOpContext works as a context manager.
        """
        ctx = _NoOpContext()
        with ctx as c:
            assert c is ctx
