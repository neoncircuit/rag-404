"""
Document ingestion: load PDF, TXT, DOCX, and Markdown files.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.handlers.error_handler import DocumentIngestionError
from src.rag.ocr import (
    cleanup_temp_pdf,
    extract_pages_from_pdf,
    get_ocr_config,
    run_pdf_ocr,
    should_run_ocr,
)
from src.rag.pdf_regions import separate_footnotes
from src.utils.logger import get_logger

logger = get_logger(__name__)

_OCR_DOCS_HINT = (
    "See docs/setup_guide.md (Optional OCR for scanned PDFs) to enable the optional local Tesseract/ocrmypdf path."
)


def _content_document_id(file_path: str) -> str:
    """
    Build a document id from the file's bytes only, not its path or name.

    Args:
        file_path: Path to the file to hash.

    Returns:
        Hex digest shared by every Document loaded from this file.
    """
    digest = hashlib.md5()
    with Path(file_path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass
class Document:
    """
    A loaded document with content and metadata.
    """

    content: str
    metadata: dict = field(default_factory=dict)
    document_id: str = ""

    def __post_init__(self):
        if not self.document_id:
            self.document_id = hashlib.md5((self.content[:200] + str(self.metadata)).encode()).hexdigest()


class DocumentLoader:
    """
    Load documents from various file formats.

    Supports PDF, TXT, Markdown, and DOCX files. All processing is local.
    PDF text extraction defaults to pypdf; optional OCR is config-gated.
    """

    def __init__(self, ocr_config: dict[str, Any] | None = None, pdf_config: dict[str, Any] | None = None) -> None:
        """
        Initialize the document loader.

        Args:
            ocr_config: Optional OCR settings override (keys: enabled, backend,
                trigger, language). When None, values are loaded from
                ``config/model_config.yaml`` under ``ingestion.ocr``.
            pdf_config: Optional PDF settings override (key: footnote_detection).
                When None, ``ingestion.pdf`` is used.
        """
        self._ocr_config = ocr_config
        self._pdf_config = pdf_config

    def _resolved_ocr_config(self) -> dict[str, Any]:
        """
        Return effective OCR settings for this loader instance.

        Returns:
            Dict with keys: enabled, backend, trigger, language.
        """
        if self._ocr_config is not None:
            defaults: dict[str, Any] = {
                "enabled": False,
                "backend": "none",
                "trigger": "on_critical",
                "language": "eng",
            }
            defaults.update(self._ocr_config)
            return defaults
        return get_ocr_config()

    def load(self, file_path: str) -> list[Document]:
        """
        Load a document, auto-detecting the file type.

        Args:
            file_path: Path to the document file.

        Returns:
            List of Document objects (one per page for PDFs, one for other types).
        """
        path = Path(file_path)
        if not path.exists():
            raise DocumentIngestionError(file_path, "File not found")

        suffix = path.suffix.lower()
        loaders = {
            ".pdf": self.load_pdf,
            ".txt": self.load_text,
            ".md": self.load_markdown,
            ".docx": self.load_docx,
        }

        loader = loaders.get(suffix)
        if not loader:
            raise DocumentIngestionError(file_path, f"Unsupported file type: {suffix}")

        return loader(file_path)

    def load_pdf(self, file_path: str) -> list[Document]:
        """
        Load a PDF file, one Document per page.

        Uses pypdf by default. When ``ingestion.ocr.enabled`` is true and the
        configured trigger matches the quality assessment, optionally runs local
        OCR (Tesseract via ocrmypdf) and re-extracts text.

        Args:
            file_path: Path to the PDF file.

        Returns:
            List of Documents, one per page.
        """
        try:
            pages, total_pages = extract_pages_from_pdf(file_path)
            documents = self._pages_to_documents(
                pages,
                file_path=file_path,
                total_pages=total_pages,
                ocr_backend=None,
            )

            quality = self.assess_pdf_quality(documents, total_pages)
            ocr_cfg = self._resolved_ocr_config()

            if should_run_ocr(
                enabled=bool(ocr_cfg.get("enabled", False)),
                trigger=str(ocr_cfg.get("trigger", "on_critical")),
                quality_status=str(quality["status"]),
            ):
                backend = str(ocr_cfg.get("backend", "none"))
                language = str(ocr_cfg.get("language", "eng"))
                logger.info(f"OCR trigger matched (status={quality['status']}, backend={backend})")
                documents = self._load_pdf_via_ocr(
                    file_path,
                    backend=backend,
                    language=language,
                )
                quality = self.assess_pdf_quality(
                    documents,
                    documents[0].metadata.get("total_pages", total_pages) if documents else total_pages,
                )
            else:
                documents = separate_footnotes(documents, file_path, self._pdf_config)

            self._warn_pdf_quality(quality)
            logger.info(f"Loaded PDF ({quality['extracted_pages']} pages with text)")
            return documents
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e)) from e

    def _load_pdf_via_ocr(
        self,
        file_path: str,
        *,
        backend: str,
        language: str,
    ) -> list[Document]:
        """
        OCR a PDF and extract page Documents from the searchable result.

        Args:
            file_path: Path to the original PDF.
            backend: OCR backend name (``tesseract``).
            language: Tesseract language code(s).

        Returns:
            List of Documents with ``ocr_backend`` metadata set.
        """
        searchable_path: str | None = None
        try:
            searchable_path = run_pdf_ocr(
                file_path,
                backend=backend,
                language=language,
            )
            pages, total_pages = extract_pages_from_pdf(searchable_path)
            return self._pages_to_documents(
                pages,
                file_path=file_path,
                total_pages=total_pages,
                ocr_backend=backend,
            )
        finally:
            cleanup_temp_pdf(searchable_path)

    @staticmethod
    def _pages_to_documents(
        pages: list[tuple[str, int]],
        *,
        file_path: str,
        total_pages: int,
        ocr_backend: str | None,
    ) -> list[Document]:
        """
        Build Document objects from extracted page texts.

        Args:
            pages: List of (text, page_number) pairs.
            file_path: Original source path stored in metadata.
            total_pages: Total page count for the PDF.
            ocr_backend: Backend name when OCR was used, else None.

        Returns:
            List of Document objects with citation metadata.
        """
        documents: list[Document] = []
        document_id = _content_document_id(file_path)
        for text, page_number in pages:
            metadata: dict[str, Any] = {
                "source": str(file_path),
                "page": page_number,
                "total_pages": total_pages,
                "file_type": "pdf",
            }
            if ocr_backend:
                metadata["ocr_backend"] = ocr_backend
            documents.append(Document(content=text, metadata=metadata, document_id=document_id))
        return documents

    @staticmethod
    def assess_pdf_quality(documents: list[Document], total_pages: int) -> dict:
        """
        Assess the quality of extracted PDF text.

        Args:
            documents: Documents extracted from the PDF.
            total_pages: Total number of pages in the PDF.

        Returns:
            Dict with keys: status ("ok" | "warning" | "critical"),
            message (human-readable), extracted_pages, total_pages, chars_per_page.
        """
        if total_pages == 0:
            return {
                "status": "ok",
                "message": "PDF has no pages.",
                "extracted_pages": 0,
                "total_pages": 0,
                "chars_per_page": 0.0,
            }

        # A page with footnotes can have two Documents
        extracted_pages = len({doc.metadata.get("page", index) for index, doc in enumerate(documents)})
        total_chars = sum(len(doc.content) for doc in documents)
        chars_per_page = total_chars / total_pages

        if extracted_pages == 0:
            return {
                "status": "critical",
                "message": (
                    "No text extracted. The PDF may be scanned or image-based; "
                    f"consider OCR before indexing. {_OCR_DOCS_HINT}"
                ),
                "extracted_pages": 0,
                "total_pages": total_pages,
                "chars_per_page": 0.0,
            }

        if chars_per_page < 100:
            return {
                "status": "warning",
                "message": (
                    f"Sparse extraction ({chars_per_page:.0f} chars/page). "
                    "The PDF may be scanned or have a poor text layer; consider OCR. "
                    f"{_OCR_DOCS_HINT}"
                ),
                "extracted_pages": extracted_pages,
                "total_pages": total_pages,
                "chars_per_page": chars_per_page,
            }

        if extracted_pages < total_pages:
            return {
                "status": "warning",
                "message": (
                    f"Only {extracted_pages}/{total_pages} pages produced text. "
                    "Some pages may be images or have unsupported encodings. "
                    f"{_OCR_DOCS_HINT}"
                ),
                "extracted_pages": extracted_pages,
                "total_pages": total_pages,
                "chars_per_page": chars_per_page,
            }

        return {
            "status": "ok",
            "message": f"Good text density ({chars_per_page:.0f} chars/page).",
            "extracted_pages": extracted_pages,
            "total_pages": total_pages,
            "chars_per_page": chars_per_page,
        }

    @staticmethod
    def _warn_pdf_quality(report: dict) -> None:
        """
        Log warnings when PDF text extraction looks poor or empty.

        Args:
            report: Quality report from ``assess_pdf_quality``.
        """
        if report["status"] in ("critical", "warning"):
            logger.warning(f"PDF text quality: {report['message']}")

    def load_text(self, file_path: str) -> list[Document]:
        """
        Load a plain text file.

        Args:
            file_path: Path to the text file.

        Returns:
            List with a single Document.
        """
        try:
            # Try UTF-8 first, fall back to latin-1
            try:
                content = Path(file_path).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                content = Path(file_path).read_text(encoding="latin-1")

            if not content.strip():
                raise DocumentIngestionError(file_path, "File is empty")

            logger.info(f"Loaded text ({len(content)} chars)")
            return [
                Document(
                    content=content,
                    metadata={
                        "source": str(file_path),
                        "file_type": "txt",
                        "char_count": len(content),
                    },
                    document_id=_content_document_id(file_path),
                )
            ]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e)) from e

    def load_markdown(self, file_path: str) -> list[Document]:
        """
        Load a Markdown file.

        Args:
            file_path: Path to the Markdown file.

        Returns:
            List with a single Document.
        """
        try:
            content = Path(file_path).read_text(encoding="utf-8")
            if not content.strip():
                raise DocumentIngestionError(file_path, "File is empty")

            logger.info(f"Loaded markdown ({len(content)} chars)")
            return [
                Document(
                    content=content,
                    metadata={
                        "source": str(file_path),
                        "file_type": "markdown",
                        "char_count": len(content),
                    },
                    document_id=_content_document_id(file_path),
                )
            ]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e)) from e

    def load_docx(self, file_path: str) -> list[Document]:
        """
        Load a DOCX file.

        Args:
            file_path: Path to the DOCX file.

        Returns:
            List with a single Document.
        """
        try:
            from docx import Document as DocxDocument
        except ImportError:
            raise DocumentIngestionError(file_path, "python-docx not installed: pip install python-docx") from None

        try:
            doc = DocxDocument(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            content = "\n\n".join(paragraphs)

            if not content.strip():
                raise DocumentIngestionError(file_path, "Document has no text content")

            logger.info(f"Loaded DOCX ({len(paragraphs)} paragraphs)")
            return [
                Document(
                    content=content,
                    metadata={
                        "source": str(file_path),
                        "file_type": "docx",
                        "paragraph_count": len(paragraphs),
                    },
                    document_id=_content_document_id(file_path),
                )
            ]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e)) from e

    def load_directory(self, dir_path: str, glob_pattern: str = "*") -> list[Document]:
        """
        Load all supported documents from a directory.

        Args:
            dir_path: Directory path.
            glob_pattern: File pattern to match (default: all files).

        Returns:
            List of all loaded Documents.
        """
        path = Path(dir_path)
        if not path.is_dir():
            raise DocumentIngestionError(dir_path, "Not a directory")

        supported = {".pdf", ".txt", ".md", ".docx"}
        documents = []

        for file_path in sorted(path.glob(glob_pattern)):
            if file_path.suffix.lower() in supported:
                try:
                    docs = self.load(str(file_path))
                    documents.extend(docs)
                except DocumentIngestionError as e:
                    logger.warning(f"Skipping {file_path}: {e}")

        logger.info(f"Loaded {len(documents)} documents from {dir_path}")
        return documents
