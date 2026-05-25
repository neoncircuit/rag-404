#!/usr/bin/env python3
"""
Standalone script to verify MLflow connectivity.

Run from project root:

    python scripts/test_mlflow_connection.py

Exits with 0 on success, 1 on failure.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_model_config
from src.utils.mlflow_client import MLflowClient


def main() -> None:
    """
    Test connectivity to the shared MLflow container.

    Reads config from model_config.yaml and checks if the
    MLflow tracking server is reachable. Prints experiment
    list on success.
    """
    config = get_model_config()
    mlflow_config = config.get("mlflow", {})

    print("MLflow Connectivity Test")
    print("=" * 40)
    print(f"  Tracking URI: {mlflow_config.get('tracking_uri', 'http://localhost:5000')}")
    print(f"  Experiment:   {mlflow_config.get('experiment_name', 'rag-404')}")
    print(f"  Enabled:      {mlflow_config.get('enabled', False)}")
    print()

    try:
        import mlflow
    except ImportError:
        print("FAIL: mlflow package not installed.")
        print("  Install with: pip install mlflow>=2.0.0")
        sys.exit(1)

    client = MLflowClient(
        tracking_uri=mlflow_config.get("tracking_uri", "http://localhost:5000"),
        experiment_name=mlflow_config.get("experiment_name", "rag-404"),
        enabled=True,
    )

    if client.enabled:
        print("PASS: Connected to MLflow server.")

        # List existing experiments
        experiments = mlflow.search_experiments()
        print(f"\n  Existing experiments ({len(experiments)}):")
        for exp in experiments:
            print(f"    - {exp.name} (id={exp.experiment_id})")
        print()
    else:
        print("FAIL: Could not reach MLflow server.")
        print("  Is the container running? Check with: docker ps --filter name=mlflow")
        sys.exit(1)


if __name__ == "__main__":
    main()
