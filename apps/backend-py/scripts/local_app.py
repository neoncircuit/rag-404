"""
Calls the running app's API from a script.
"""

import http.client
import json
from typing import Any

from src.handlers.error_handler import DemoError

REPLY_SECONDS = 300  # An answer on a slow computer


class LocalApp:
    """
    Calls the app's API. ``http.client`` ignores proxy settings, so nothing leaves this computer.
    """

    def __init__(self, host: str, port: int) -> None:
        """
        Remember the address.

        Args:
            host: Local host name.
            port: Port of the app.
        """
        self.host = host
        self.port = port
        self.url = f"http://{host}:{port}"

    def call(self, method: str, path: str, body: bytes | None = None, headers: dict[str, str] | None = None) -> str:
        """
        Send one request.

        Args:
            method: HTTP method.
            path: Path with ``/api``.
            body: Request body.
            headers: Extra headers.

        Returns:
            Text of the reply.

        Raises:
            DemoError: If the app refuses.
            OSError: If the app does not answer.
        """
        connection = http.client.HTTPConnection(self.host, self.port, timeout=REPLY_SECONDS)
        try:
            connection.request(method, path, body, headers or {})
            reply = connection.getresponse()
            text = reply.read().decode("utf-8")
        except http.client.HTTPException as err:
            raise DemoError(f"{self.url} is not this app: {err!r}") from err
        finally:
            connection.close()
        if reply.status >= 400:
            raise DemoError(f"The app refused {method} {path}: {_error_message(text)}")
        return text

    def json(self, method: str, path: str, value: dict | None = None) -> Any:  # Any: the shape depends on the path
        """
        Send and read JSON.

        Args:
            method: HTTP method.
            path: Path with ``/api``.
            value: Value to send.

        Returns:
            The decoded reply.
        """
        body = None if value is None else json.dumps(value).encode()
        text = self.call(method, path, body, {"Content-Type": "application/json"})
        try:
            return json.loads(text)
        except json.JSONDecodeError as err:
            raise DemoError(f"{self.url} is not this app: the reply to {path} is not JSON") from err


def _error_message(text: str) -> str:
    """
    Read the message of an error reply.
    """
    try:
        return json.loads(text)["error"]["message"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return "no reason given"
