"""
MLflow connectivity client for experiment tracking.

Provides a thin wrapper around mlflow to handle configuration,
connectivity checks, and graceful degradation when MLflow is
unavailable.
"""

import os
from typing import Any

from src.utils.logger import get_logger

logger = get_logger(__name__)


class MLflowClient:
    """
    Manages MLflow connection and experiment setup for rag-404.

    Reads tracking URI from environment variable MLFLOW_TRACKING_URI,
    falling back to the config file. Supports graceful degradation
    when MLflow is not installed or the server is unreachable.

    Args:
        tracking_uri: MLflow tracking server URI.
        experiment_name: Name for this project's experiment.
        enabled: Whether MLflow tracking is active.
    """

    def __init__(
        self,
        tracking_uri: str = "http://localhost:5000",
        experiment_name: str = "rag-404",
        enabled: bool = False,
    ) -> None:
        self._tracking_uri = os.getenv("MLFLOW_TRACKING_URI", tracking_uri)
        self._experiment_name = experiment_name
        self._enabled = enabled
        self._mlflow: Any = None
        self._connected: bool = False

        if self._enabled:
            self._initialize()

    @classmethod
    def from_config(cls, config: dict) -> "MLflowClient":
        """
        Create an MLflowClient from the model_config.yaml mlflow section.

        Args:
            config: The 'mlflow' sub-dict from model config.

        Returns:
            Configured MLflowClient instance.
        """
        return cls(
            tracking_uri=config.get("tracking_uri", "http://localhost:5000"),
            experiment_name=config.get("experiment_name", "rag-404"),
            enabled=config.get("enabled", False),
        )

    def _initialize(self) -> None:
        """
        Attempt to import mlflow and verify connectivity.
        """
        try:
            import mlflow

            self._mlflow = mlflow
            self._mlflow.set_tracking_uri(self._tracking_uri)
            self._connected = self.test_connection()
            if self._connected:
                self._mlflow.set_experiment(self._experiment_name)
                logger.info(
                    "MLflow connected: %s (experiment: %s)",
                    self._tracking_uri,
                    self._experiment_name,
                )
            else:
                logger.warning("MLflow server unreachable at %s", self._tracking_uri)
        except ImportError:
            logger.warning("mlflow package not installed. Install with: pip install mlflow")
        except Exception as e:
            logger.warning("MLflow initialization failed: %s", e)

    def test_connection(self) -> bool:
        """
        Verify that the MLflow tracking server is reachable.

        Returns:
            True if the server responds, False otherwise.
        """
        if self._mlflow is None:
            return False
        try:
            self._mlflow.search_experiments(max_results=1)
            return True
        except Exception as e:
            logger.warning("MLflow connectivity test failed: %s", e)
            return False

    @property
    def enabled(self) -> bool:
        """
        Check if MLflow tracking is both enabled and connected.

        Returns:
            True if MLflow is ready to log experiments.
        """
        return self._enabled and self._connected

    @property
    def tracking_uri(self) -> str:
        """
        Get the configured tracking URI.

        Returns:
            The MLflow tracking server URI.
        """
        return self._tracking_uri

    @property
    def run_id(self) -> str | None:
        """Return the active MLflow run ID, or None when tracking is unavailable."""
        if not self.enabled or self._mlflow is None:
            return None
        try:
            active = self._mlflow.active_run()
            return active.info.run_id if active is not None else None
        except Exception:
            return None

    @property
    def experiment_name(self) -> str:
        """
        Get the experiment name.

        Returns:
            The MLflow experiment name for this project.
        """
        return self._experiment_name

    def start_run(self, run_name: str | None = None) -> Any:
        """
        Start a new MLflow run if tracking is enabled.

        Args:
            run_name: Optional human-readable name for the run.

        Returns:
            MLflow run context manager, or a no-op context manager
            if MLflow is disabled.
        """
        if self.enabled and self._mlflow is not None:
            return self._mlflow.start_run(run_name=run_name)
        return _NoOpContext()

    def log_params(self, params: dict[str, Any]) -> None:
        """
        Log parameters to the current MLflow run.

        Args:
            params: Dictionary of parameter names to values.
        """
        if self.enabled and self._mlflow is not None:
            self._mlflow.log_params(params)

    def log_metrics(self, metrics: dict[str, float], step: int | None = None) -> None:
        """
        Log metrics to the current MLflow run.

        Args:
            metrics: Dictionary of metric names to values.
            step: Optional step number for time-series metrics.
        """
        if self.enabled and self._mlflow is not None:
            self._mlflow.log_metrics(metrics, step=step)


class _NoOpContext:
    """
    No-op context manager used when MLflow is disabled.

    Allows `with client.start_run():` to work regardless
    of whether MLflow is connected.
    """

    def __enter__(self) -> "_NoOpContext":
        return self

    def __exit__(self, *args: Any) -> None:
        pass
