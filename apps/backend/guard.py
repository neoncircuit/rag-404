"""
Request checks and response headers, as plain ASGI middleware.
"""

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from apps.backend.errors import error_body, error_response
from apps.backend.settings import WebSettings

FOREIGN_SITES = frozenset({"cross-site", "same-site"})


class OriginGuard:
    """
    Rejects requests from other sites and adds the Content-Security-Policy to every response.
    """

    def __init__(self, app: ASGIApp, settings: WebSettings, policy: str) -> None:
        """
        Wrap an application.

        Args:
            app: Application to protect.
            settings: Accepted hosts and origins.
            policy: Finished Content-Security-Policy for every response.
        """
        self._app = app
        self._hosts = settings.host_headers
        self._origins = settings.origins
        self._policy = policy

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Check one request, then pass it on.

        Args:
            scope: Connection details.
            receive: Reads the request.
            send: Writes the response.
        """
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        started = False

        async def send_with_headers(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                MutableHeaders(scope=message)["Content-Security-Policy"] = self._policy
            await send(message)

        if not self._is_allowed(Headers(scope=scope)):
            body = error_body("forbidden_origin", "The request did not come from this app.")
            await JSONResponse(body, status_code=403)(scope, receive, send_with_headers)
            return

        try:
            await self._app(scope, receive, send_with_headers)
        except Exception as err:
            if started:
                raise
            await error_response(err)(scope, receive, send_with_headers)

    def _is_allowed(self, headers: Headers) -> bool:
        """
        Decide whether a request comes from the app itself.

        Args:
            headers: Request headers.

        Returns:
            True if the host and origin are the app's own.
        """
        if headers.get("host", "").lower() not in self._hosts:
            return False
        origin = headers.get("origin")
        if origin is not None:
            return origin in self._origins
        return headers.get("sec-fetch-site") not in FOREIGN_SITES
