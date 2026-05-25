"""
Logging utilities for the RAG system.
"""

import logging
import logging.config
from pathlib import Path

from config import load_config, PROJECT_ROOT


_initialized = False


def setup_logging(config_path: str | None = None) -> None:
    """
    Initialize logging from the YAML configuration.

    Args:
        config_path: Optional path to a logging config file.
                     Defaults to config/logging_config.yaml.
    """
    global _initialized
    if _initialized:
        return

    try:
        config = load_config(config_path or "logging_config")

        # Ensure the log output directory exists
        for handler in config.get("handlers", {}).values():
            if "filename" in handler:
                log_path = PROJECT_ROOT / handler["filename"]
                log_path.parent.mkdir(parents=True, exist_ok=True)
                handler["filename"] = str(log_path)

        logging.config.dictConfig(config)
    except (FileNotFoundError, ValueError):
        # Fallback to basic logging if config is unavailable
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        logging.getLogger(__name__).warning(
            "Could not load logging config, using basic configuration"
        )

    _initialized = True


def get_logger(name: str) -> logging.Logger:
    """
    Get a named logger, initializing logging if needed.

    Args:
        name: Logger name, typically __name__ of the calling module.

    Returns:
        Configured logger instance.
    """
    setup_logging()
    return logging.getLogger(name)
