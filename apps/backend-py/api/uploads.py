"""
Reading uploads into temporary files, checking names and extracting previews.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO
from urllib.parse import unquote

from fastapi import Request

from api.events import base_name
from api.schemas import UPLOAD_TYPES
from src.handlers.error_handler import DocumentIngestionError
from src.rag.ingestion import DocumentLoader
from src.utils.logger import get_logger

logger = get_logger(__name__)

MAX_FILENAME_CHARS = 255
_BAD_PERCENT = re.compile(r"%(?![0-9A-Fa-f]{2})")


def clean_filename(raw: str | None) -> str | None:
    """
    Decode the name from ``X-Filename`` and remove folders and control characters.

    Args:
        raw: Percent-encoded UTF-8 header value, or None when absent.

    Returns:
        Usable file name, or None when the header is missing or unusable.
    """
    if not raw or _BAD_PERCENT.search(raw):
        return None
    try:
        decoded = unquote(raw, encoding="utf-8", errors="strict")
    except UnicodeDecodeError:
        return None

    name = "".join(ch for ch in base_name(decoded) if unicodedata.category(ch) != "Cc").strip()
    if name in {"", ".", ".."}:
        return None
    if len(name) > MAX_FILENAME_CHARS:
        suffix = Path(name).suffix
        if suffix and len(suffix) < MAX_FILENAME_CHARS:
            name = name[: MAX_FILENAME_CHARS - len(suffix)] + suffix
        else:
            name = name[:MAX_FILENAME_CHARS]
    return name


def upload_suffix(name: str) -> str | None:
    """
    Check that the cleaned name has an accepted extension.

    Args:
        name: Cleaned file name.

    Returns:
        Lower-case extension, or None when the type is not accepted.
    """
    suffix = Path(name).suffix.lower()
    return suffix if suffix in UPLOAD_TYPES else None


def remove_temp(path: str | None) -> None:
    """
    Delete a temporary upload file without letting a failure escape.

    Args:
        path: File path to delete, or None.
    """
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not delete a temporary upload file.")


def _open_temp(suffix: str) -> tuple[BinaryIO, str]:
    """
    Create a temporary file for an upload.

    Args:
        suffix: Extension that keeps the loader's type detection working.

    Returns:
        Open binary file and its path.
    """
    handle: BinaryIO = NamedTemporaryFile(delete=False, suffix=suffix)  # noqa: SIM115 - closed by save_upload()
    return handle, str(handle.name)


async def save_upload(request: Request, suffix: str, max_bytes: int) -> tuple[str, bool]:
    """
    Write the request body to a temporary file while counting its size.

    Args:
        request: Upload request whose body is the file.
        suffix: Extension for the temporary file.
        max_bytes: Largest accepted body.

    Returns:
        Pair of temporary path and whether the body was too large.
    """
    handle, path = _open_temp(suffix)
    total = 0
    try:
        with handle:
            async for chunk in request.stream():
                if not chunk:
                    continue
                total += len(chunk)
                if total > max_bytes:
                    return path, True
                handle.write(chunk)
    except BaseException:
        remove_temp(path)
        raise
    return path, False


def build_preview(file_path: str) -> dict:
    """
    Extract a preview from a temporary file without storing it.

    Args:
        file_path: Temporary upload path.

    Returns:
        Text preview, character count, and PDF-only page count and quality.
    """
    documents = DocumentLoader().load(file_path)
    text = "\n\n".join(doc.content for doc in documents)
    if not text.strip():
        raise DocumentIngestionError("upload", "No text was found")

    pages: int | None = None
    quality: dict | None = None
    if Path(file_path).suffix.lower() == ".pdf":
        pages = max((int(doc.metadata.get("total_pages", 0)) for doc in documents), default=0)
        report = DocumentLoader.assess_pdf_quality(documents, pages)
        quality = {"status": report["status"], "message": report["message"]}
    return {"text": text[:2000], "characters": len(text), "pages": pages, "quality": quality}
