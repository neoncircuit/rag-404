"""
Factory function for creating judge backend instances.

Follows the same deferred-import pattern as src/llm/utils.py create_client().
Merges shared judge settings (temperature, max_tokens) with per-backend
model settings so each backend gets the right default model.
"""

from config import get_model_config
from src.eval.judge_base import JudgeBase


def _get_judge_config(
    backend: str,
    override: dict | None = None,
) -> dict:
    """
    Build a merged config for a specific judge backend.

    Combines shared settings (temperature, max_tokens) with the
    backend-specific sub-dict (model, host, etc.).

    Args:
        backend: Backend name (ollama, gemini, anthropic).
        override: Optional config override. If provided, used directly
            without merging from YAML config.

    Returns:
        Merged config dict for the judge constructor.
    """
    model_cfg = get_model_config()
    judge_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {}).get("judge", {})

    shared_keys = {"temperature", "max_tokens"}
    shared = {k: v for k, v in judge_cfg.items() if k in shared_keys}

    backend_specific = judge_cfg.get(backend, {})

    merged = {**shared, **backend_specific}

    if override:
        merged.update(override)

    return merged


def create_judge(
    backend: str | None = None,
    config: dict | None = None,
) -> JudgeBase:
    """
    Factory function to create the appropriate judge backend.

    Args:
        backend: Judge backend name. One of "ollama", "gemini", "anthropic".
            Defaults to config value, then "ollama".
        config: Optional config dict override. Merged on top of YAML config.

    Returns:
        An instance of JudgeBase.

    Raises:
        ValueError: If backend name is unrecognized.
    """
    if backend is None:
        model_cfg = get_model_config()
        eval_cfg = model_cfg.get("advanced_rag", {}).get("evaluation", {})
        judge_cfg = eval_cfg.get("judge", {})
        backend = judge_cfg.get("backend", "ollama")

    merged_config = _get_judge_config(backend, override=config)

    if backend == "ollama":
        from src.eval.ollama_judge import OllamaJudge

        return OllamaJudge(config=merged_config)
    elif backend == "gemini":
        from src.eval.gemini_judge import GeminiJudge

        return GeminiJudge(config=merged_config)
    elif backend == "anthropic":
        from src.eval.anthropic_judge import AnthropicJudge

        return AnthropicJudge(config=merged_config)
    else:
        raise ValueError(
            f"Unknown judge backend: '{backend}'. "
            f"Supported: ollama, gemini, anthropic"
        )
