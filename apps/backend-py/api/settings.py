"""
Web API settings from ``config/model_config.yaml`` and the environment.
"""

import os
from dataclasses import dataclass

from config import get_model_config
from src.handlers.error_handler import InvalidArgumentError
from src.rag.document_types import type_names

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})
MAX_PORT = 65535


@dataclass(frozen=True)
class WebSettings:
    """
    Address of the local server and what it accepts.

    Args:
        host: Address to listen on. Loopback, except 0.0.0.0 in container mode.
        port: Port to listen on.
        allowed_hosts: Host names accepted in the ``Host`` header, without a port.
        dev: Accept the live Next.js page on ``port + 1`` for both local names.
        max_upload_mb: Largest accepted upload, used by the document endpoints.
    """

    host: str = "127.0.0.1"
    port: int = 8404
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost")
    dev: bool = False
    max_upload_mb: int = 50

    @property
    def host_headers(self) -> frozenset[str]:
        """
        ``Host`` header values that reach this server legitimately.
        """
        return frozenset(f"{name.lower()}:{self.port}" for name in self.allowed_hosts)

    @property
    def origins(self) -> frozenset[str]:
        """
        ``Origin`` header values of the app's own pages.
        """
        own = {f"http://{value}" for value in self.host_headers}
        if self.dev:
            own |= {f"http://127.0.0.1:{self.port + 1}", f"http://localhost:{self.port + 1}"}
        return frozenset(own)


def load_web_settings(*, dev: bool = False, container: bool = False) -> WebSettings:
    """
    Load the ``web:`` section, with ``WEB_PORT`` on top.

    Args:
        dev: Accept the live page's origins.
        container: Listen on ``0.0.0.0`` inside a container.

    Returns:
        Validated settings.
    """
    if dev and container:
        raise InvalidArgumentError("--dev/--container", "cannot be used together")

    web = get_model_config().get("web", {})
    defaults = WebSettings()

    host = web.get("host", defaults.host)
    if host not in LOOPBACK_HOSTS:
        raise InvalidArgumentError("web.host", "only 127.0.0.1 or localhost is allowed")

    raw_port = os.getenv("WEB_PORT") or web.get("port", defaults.port)
    try:
        port = int(raw_port)
    except (TypeError, ValueError) as err:
        raise InvalidArgumentError("WEB_PORT", "must be a whole number") from err
    if not 1 <= port <= MAX_PORT:
        raise InvalidArgumentError("WEB_PORT", f"must be between 1 and {MAX_PORT}")

    return WebSettings(
        host="0.0.0.0" if container else host,
        port=port,
        allowed_hosts=tuple(web.get("allowed_hosts", defaults.allowed_hosts)),
        dev=dev,
        max_upload_mb=web.get("max_upload_mb", defaults.max_upload_mb),
    )


def max_context_chunks() -> int | None:
    """
    Read how many chunks safety layer 2 passes on to the model.

    Returns:
        The limit, or None if the layer is switched off.
    """
    security = get_model_config().get("security", {})
    retrieval = security.get("retrieval", {})
    is_on = retrieval.get("sanitize_context", True) or retrieval.get("injection_detection", True)
    return retrieval.get("max_chunks", 5) if security.get("enabled", True) and is_on else None


def document_type_choices() -> dict:
    """
    Read the types a document can have, and whether the model suggests one.

    Returns:
        Names and the configured switch.
    """
    section = get_model_config().get("document_types", {})
    return {"options": type_names(section), "suggest": bool(section.get("suggest", False))}


def question_guard_default() -> bool | None:
    """
    Read whether questions that order the model to ignore its sources are refused.

    Returns:
        The configured value, or None if security is switched off and the guard with it.
    """
    security = get_model_config().get("security", {})
    if not security.get("enabled", True):
        return None
    return bool((security.get("query") or {}).get("refuse_injection", False))
