"""
Web API settings from ``config/model_config.yaml`` and the environment.
"""

import os
from dataclasses import dataclass

from config import get_model_config
from src.handlers.error_handler import InvalidArgumentError

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})
MAX_PORT = 65535


@dataclass(frozen=True)
class WebSettings:
    """
    Address of the local server and what it accepts.

    Args:
        host: Loopback address to listen on.
        port: Port to listen on.
        allowed_hosts: Host names accepted in the ``Host`` header, without a port.
        dev_origin: Extra origin accepted while the frontend runs on its own dev server.
        max_upload_mb: Largest accepted upload, used by the document endpoints.
    """

    host: str = "127.0.0.1"
    port: int = 8404
    allowed_hosts: tuple[str, ...] = ("127.0.0.1", "localhost")
    dev_origin: str | None = None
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
        return frozenset(own | {self.dev_origin} if self.dev_origin else own)


def load_web_settings() -> WebSettings:
    """
    Load the ``web:`` section, with ``WEB_PORT`` on top.

    Returns:
        Validated settings.
    """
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
        host=host,
        port=port,
        allowed_hosts=tuple(web.get("allowed_hosts", defaults.allowed_hosts)),
        dev_origin=web.get("dev_origin"),
        max_upload_mb=web.get("max_upload_mb", defaults.max_upload_mb),
    )
