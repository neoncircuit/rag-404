"""
Configuration loader for the RAG system.
"""

import os
from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).parent
PROJECT_ROOT = CONFIG_DIR.resolve().parents[2]

# Read when huggingface_hub is first imported. Without it, loading a model contacts huggingface.co once a day
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"


def resolve_path(path: str | Path) -> Path:
    """
    Resolve a project-relative path from the repository root.

    Args:
        path: Absolute or project-relative path.

    Returns:
        The absolute path, unchanged if the input was absolute.
    """
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return PROJECT_ROOT / candidate


def load_config(config_name: str) -> dict:
    """
    Load a YAML configuration file by name.

    Args:
        config_name: Name of the config file (with or without .yaml extension).

    Returns:
        Dictionary containing the configuration.
    """
    if not config_name.endswith(".yaml"):
        config_name = f"{config_name}.yaml"

    config_path = CONFIG_DIR / config_name
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path) as f:
        return yaml.safe_load(f) or {}


def get_model_config() -> dict:
    """
    Load the model configuration.

    Returns:
        Dict containing model configuration with environment variable overrides applied.
    """
    config = load_config("model_config")

    # Apply environment variable overrides
    if os.getenv("OLLAMA_HOST"):
        config.setdefault("ollama", {})["host"] = os.getenv("OLLAMA_HOST")
    if os.getenv("MODELS_DIR"):
        config["models_directory"] = os.getenv("MODELS_DIR")
    if os.getenv("DATA_DIR"):
        config["data_directory"] = os.getenv("DATA_DIR")
    if os.getenv("MLFLOW_TRACKING_URI"):
        config.setdefault("mlflow", {})["tracking_uri"] = os.getenv("MLFLOW_TRACKING_URI")
    if refuse_injection := os.getenv("REFUSE_INJECTION"):
        config.setdefault("security", {}).setdefault("query", {})["refuse_injection"] = (
            refuse_injection.lower() == "true"
        )

    return config


def get_prompt_config() -> dict:
    """
    Load the prompt templates configuration.

    Returns:
        Dict containing prompt template definitions.
    """
    return load_config("prompt_templates")


def get_logging_config() -> dict:
    """
    Load the logging configuration.

    Returns:
        Dict containing logging configuration settings.
    """
    return load_config("logging_config")
