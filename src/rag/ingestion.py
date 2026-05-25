"""
Document ingestion: load PDF, TXT, DOCX, and Markdown files.
"""

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from src.handlers.error_handler import DocumentIngestionError
from src.utils.logger import get_logger

logger = get_logger(__name__)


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
            self.document_id = hashlib.md5(
                (self.content[:200] + str(self.metadata)).encode()
            ).hexdigest()


class DocumentLoader:
    """
    Load documents from various file formats.

    Supports PDF, TXT, Markdown, and DOCX files. All processing is local.
    """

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
            raise DocumentIngestionError(
                file_path, f"Unsupported file type: {suffix}"
            )

        return loader(file_path)

    def load_pdf(self, file_path: str) -> list[Document]:
        """
        Load a PDF file, one Document per page.

        Args:
            file_path: Path to the PDF file.

        Returns:
            List of Documents, one per page.
        """
        try:
            from pypdf import PdfReader
        except ImportError:
            raise DocumentIngestionError(file_path, "pypdf not installed: pip install pypdf")

        try:
            reader = PdfReader(file_path)
            documents = []

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    documents.append(Document(
                        content=text,
                        metadata={
                            "source": str(file_path),
                            "page": i + 1,
                            "total_pages": len(reader.pages),
                            "file_type": "pdf",
                        },
                    ))

            logger.info(f"Loaded PDF: {file_path} ({len(documents)} pages with text)")
            return documents
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e))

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

            logger.info(f"Loaded text: {file_path} ({len(content)} chars)")
            return [Document(
                content=content,
                metadata={
                    "source": str(file_path),
                    "file_type": "txt",
                    "char_count": len(content),
                },
            )]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e))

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

            logger.info(f"Loaded markdown: {file_path} ({len(content)} chars)")
            return [Document(
                content=content,
                metadata={
                    "source": str(file_path),
                    "file_type": "markdown",
                    "char_count": len(content),
                },
            )]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e))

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
            raise DocumentIngestionError(
                file_path, "python-docx not installed: pip install python-docx"
            )

        try:
            doc = DocxDocument(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            content = "\n\n".join(paragraphs)

            if not content.strip():
                raise DocumentIngestionError(file_path, "Document has no text content")

            logger.info(f"Loaded DOCX: {file_path} ({len(paragraphs)} paragraphs)")
            return [Document(
                content=content,
                metadata={
                    "source": str(file_path),
                    "file_type": "docx",
                    "paragraph_count": len(paragraphs),
                },
            )]
        except DocumentIngestionError:
            raise
        except Exception as e:
            raise DocumentIngestionError(file_path, str(e))

    def load_directory(
        self, dir_path: str, glob_pattern: str = "*"
    ) -> list[Document]:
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
