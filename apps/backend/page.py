"""
Serves the built chat page next to the API.
"""

import base64
import hashlib
import logging
from html.parser import HTMLParser
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from apps.backend.errors import error_body

logger = logging.getLogger(__name__)

NOT_BUILT = "The page has not been built. Run `pnpm build` in apps/frontend-ts, then restart the server."


class _InlineScripts(HTMLParser):
    """
    Collects the text of every script that has no ``src``.
    """

    def __init__(self) -> None:
        """
        Start without scripts.
        """
        super().__init__()
        self.scripts: list[str] = []
        self._inside = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """
        Start a new script when an inline one opens.
        """
        self._inside = tag == "script" and "src" not in dict(attrs)
        if self._inside:
            self.scripts.append("")

    def handle_endtag(self, tag: str) -> None:
        """
        Stop collecting.
        """
        self._inside = False

    def handle_data(self, data: str) -> None:
        """
        Collect script text. The parser leaves it exactly as written.
        """
        if self._inside:
            self.scripts[-1] += data


def script_hashes(html: str) -> list[str]:
    """
    Hash the inline scripts of a page, for use in its Content-Security-Policy.

    Args:
        html: Text of the page.

    Returns:
        One ``'sha256-…'`` source per script, in page order.
    """
    parser = _InlineScripts()
    parser.feed(html)
    parser.close()
    digests = (hashlib.sha256(script.encode()).digest() for script in parser.scripts)
    return [f"'sha256-{base64.b64encode(digest).decode()}'" for digest in digests]


def page_policy(folder: Path) -> str:
    """
    Build the Content-Security-Policy. It allows the scripts of the page as it is built now.

    Args:
        folder: Folder of the built page, which may be missing.

    Returns:
        Value of the header.
    """
    index = folder / "index.html"
    hashes = script_hashes(index.read_text(encoding="utf-8")) if index.is_file() else []
    return "; ".join(
        [
            "default-src 'self'",
            "connect-src 'self'",
            " ".join(["script-src 'self'", *hashes]),
            "object-src 'none'",
            "base-uri 'none'",
            "form-action 'self'",
            "frame-ancestors 'none'",
        ]
    )


def add_page(app: FastAPI, folder: Path) -> None:
    """
    Add the routes of the page. Mounting the whole folder at ``/`` would break the API's 404 and 405 replies.

    Args:
        app: Application that already has the API routes.
        folder: Folder of the built page. If it is missing, ``/`` explains how to build it.
    """
    if not (folder / "index.html").is_file():
        logger.warning(NOT_BUILT)

        @app.get("/")
        async def not_built() -> JSONResponse:
            """
            Say how to build the page.
            """
            return JSONResponse(error_body("page_not_built", NOT_BUILT), status_code=503)

        return

    app.mount("/_next", StaticFiles(directory=folder / "_next"))

    @app.get("/")
    async def index() -> FileResponse:
        """
        Send the page. Browsers must ask again each time, so an old page never meets new hashes.
        """
        return FileResponse(folder / "index.html", headers={"Cache-Control": "no-cache"})

    @app.get("/icon.svg")
    async def icon() -> FileResponse:
        """
        Send the icon that the page links to.
        """
        return FileResponse(folder / "icon.svg")
