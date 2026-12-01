"""
Optional local OCR backends for scanned or image-based PDFs.

Default PDF extraction uses pypdf only. This module is loaded lazily when
``ingestion.ocr.enabled`` is true in config. Dependencies (ocrmypdf / Tesseract)
are optional and must not be required for the default install.
"""

from __future__ import annotations

import importlib
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.handlers.error_handler import DocumentIngestionError
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_BACKENDS = frozenset({"none", "tesseract"})
VALID_TRIGGERS = frozenset({"on_critical", "on_warning", "always"})

# Reserved for a future optional GPU path — not implemented.
_RESERVED_BACKENDS = frozenset({"unlimited_ocr"})

INSTALL_HINT = (
    "Optional OCR requires system Tesseract plus: pip install -r requirements-ocr.txt "
    "(or pip install 'rag-offline[ocr]'). See docs/setup_guide.md."
)


def get_ocr_config(config: dict | None = None) -> dict[str, Any]:
    """
    Resolve OCR settings from model config with safe defaults.

    Args:
        config: Full model config dict. Loaded via ``get_model_config()`` when None.

    Returns:
        Dict with keys: enabled, backend, trigger, language.
    """
    if config is None:
        from config import get_model_config

        config = get_model_config()

    ocr_cfg = (config.get("ingestion") or {}).get("ocr") or {}
    backend = str(ocr_cfg.get("backend", "none")).lower()
    trigger = str(ocr_cfg.get("trigger", "on_critical")).lower()
    language = str(ocr_cfg.get("language", "eng"))

    return {
        "enabled": bool(ocr_cfg.get("enabled", False)),
        "backend": backend,
        "trigger": trigger,
        "language": language,
    }


def should_run_ocr(*, enabled: bool, trigger: str, quality_status: str) -> bool:
    """
    Decide whether the OCR fallback should run for a PDF quality report.

    Args:
        enabled: Whether OCR is enabled in config.
        trigger: One of ``on_critical``, ``on_warning``, or ``always``.
        quality_status: Status from ``DocumentLoader.assess_pdf_quality``
            (``ok``, ``warning``, or ``critical``).

    Returns:
        True when OCR should run for this extraction result.
    """
    if not enabled:
        return False

    normalized = trigger.lower()
    if normalized not in VALID_TRIGGERS:
        logger.warning(f"Unknown OCR trigger '{trigger}'; treating as on_critical")
        normalized = "on_critical"

    if normalized == "always":
        return True
    if normalized == "on_warning":
        return quality_status in ("critical", "warning")
    # on_critical
    return quality_status == "critical"


def create_searchable_pdf(
    source_path: str,
    *,
    language: str = "eng",
    ocr_callable: Callable[..., Any] | None = None,
) -> str:
    """
    Run local Tesseract OCR via ocrmypdf and write a searchable PDF.

    Args:
        source_path: Path to the input PDF.
        language: Tesseract language code(s), e.g. ``eng`` or ``eng+fra``.
        ocr_callable: Optional injectable OCR function for tests. Signature matches
            ``ocrmypdf.ocr(input_file, output_file, **kwargs)``.

    Returns:
        Path to a temporary searchable PDF. Caller must delete the file.

    Raises:
        DocumentIngestionError: If optional dependencies are missing or OCR fails.
    """
    if ocr_callable is None:
        try:
            ocrmypdf = importlib.import_module("ocrmypdf")
        except ImportError as err:
            raise DocumentIngestionError(source_path, INSTALL_HINT) from err
        ocr_callable = ocrmypdf.ocr

    output_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            output_path = tmp.name

        ocr_callable(
            source_path,
            output_path,
            language=language,
            force_ocr=True,
            progress_bar=False,
        )
        logger.info(f"OCR produced searchable PDF for {source_path}")
        return output_path
    except DocumentIngestionError:
        if output_path and os.path.exists(output_path):
            os.unlink(output_path)
        raise
    except Exception as err:
        if output_path and os.path.exists(output_path):
            os.unlink(output_path)
        raise DocumentIngestionError(
            source_path,
            f"OCR failed: {err}. Ensure the Tesseract binary is installed. {INSTALL_HINT}",
        ) from err


def run_pdf_ocr(
    source_path: str,
    *,
    backend: str,
    language: str = "eng",
    ocr_callable: Callable[..., Any] | None = None,
) -> str:
    """
    Dispatch PDF OCR to the configured optional backend.

    Args:
        source_path: Path to the input PDF.
        backend: OCR backend name (``tesseract``; ``unlimited_ocr`` is reserved).
        language: Tesseract language code(s).
        ocr_callable: Optional injectable OCR function for tests.

    Returns:
        Path to a temporary searchable PDF. Caller must delete the file.

    Raises:
        DocumentIngestionError: For missing deps, unimplemented backends, or OCR failure.
    """
    normalized = backend.lower()
    if normalized in _RESERVED_BACKENDS:
        raise DocumentIngestionError(
            source_path,
            (
                "Unlimited-OCR backend is not implemented. "
                "Use backend: tesseract for CPU-friendly local OCR, "
                "or see docs/setup_guide.md for the future optional GPU path."
            ),
        )

    if normalized == "none" or normalized not in VALID_BACKENDS:
        raise DocumentIngestionError(
            source_path,
            f"OCR backend '{backend}' is not available. Set ingestion.ocr.backend to 'tesseract'.",
        )

    if normalized == "tesseract":
        return create_searchable_pdf(
            source_path,
            language=language,
            ocr_callable=ocr_callable,
        )

    raise DocumentIngestionError(source_path, f"Unsupported OCR backend: {backend}")


def extract_pages_from_pdf(file_path: str) -> tuple[list[tuple[str, int]], int]:
    """
    Extract non-empty page texts from a PDF with pypdf.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Tuple of (list of (text, page_number) pairs, total_pages).
    """
    try:
        from pypdf import PdfReader
    except ImportError as err:
        raise DocumentIngestionError(file_path, "pypdf not installed: pip install pypdf") from err

    try:
        reader = PdfReader(file_path)
        pages: list[tuple[str, int]] = []
        for index, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages.append((text, index + 1))
        return pages, len(reader.pages)
    except DocumentIngestionError:
        raise
    except Exception as err:
        raise DocumentIngestionError(file_path, str(err)) from err


def cleanup_temp_pdf(path: str | None) -> None:
    """
    Delete a temporary PDF path if it exists.

    Args:
        path: Temporary file path, or None.
    """
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError as err:
        logger.warning(f"Could not delete temporary OCR PDF {path}: {err}")
