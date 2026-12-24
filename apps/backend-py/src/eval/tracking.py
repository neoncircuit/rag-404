"""Log evaluation configurations to MLflow without risking the results JSON."""

from __future__ import annotations

import logging

from src.utils.mlflow_client import MLflowClient

logger = logging.getLogger(__name__)


def create_tracker(mlflow_config: dict) -> MLflowClient:
    """
    Create an MLflow client that is on even when the app config has MLflow off.

    Args:
        mlflow_config: The ``mlflow`` section of the model config.

    Returns:
        MLflow client; its ``enabled`` is False when the server is unreachable.
    """
    return MLflowClient.from_config({**mlflow_config, "enabled": True})


def _flat_metrics(block: dict) -> dict[str, float]:
    """
    Flatten the aggregates of one configuration into MLflow metric names.

    Args:
        block: Configuration block from the results JSON.

    Returns:
        Metrics named ``<overall or category>_<aggregate>``.
    """
    groups = {"overall": block["aggregates"]["overall"], **block["aggregates"]["by_category"]}
    metrics = {f"{group}_{key}": float(value) for group, values in groups.items() for key, value in values.items()}
    return {
        **metrics,
        "chunks": float(block["chunks"]),
        "judge_failures": float(block["judge_failures"]),
        "errors": float(len(block["errors"])),
    }


def log_configuration(mlflow, payload: dict, block: dict) -> str | None:
    """
    Log one finished configuration as an MLflow run.

    Args:
        mlflow: MLflow client.
        payload: Top level of the results JSON.
        block: Finished configuration block.

    Returns:
        MLflow run id, or None when logging was not possible.
    """
    params = {
        "config": block["name"],
        "domain": payload["domain"],
        "generation_model": payload["generation_model"],
        "judge_backend": payload["judge"]["backend"],
        "judge_model": payload["judge"]["model"],
        "judge_uses_notes": payload["judge"]["uses_notes"],
        "git_commit": payload["git_commit"],
        "golden_sha256": payload["golden_file"]["sha256"],
        "limit": payload["limit"],
        "allow_unverified": payload["allow_unverified"],
        "results_json": payload["output_path"],
        **block["settings"],
    }
    try:
        with mlflow.start_run(run_name=f"eval-{payload['domain']}-{block['name']}"):
            mlflow.log_params(params)
            mlflow.log_metrics(_flat_metrics(block))
            return mlflow.run_id
    except Exception:
        logger.warning("MLflow logging failed; the results JSON is still written", exc_info=True)
        return None
