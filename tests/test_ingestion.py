"""
Tests for document ingestion.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.handlers.error_handler import DocumentIngestionError
from src.rag.ingestion import Document, DocumentLoader


class TestDocument:
    def test_auto_id(self):
        doc = Document(content="Test content")
        assert doc.document_id != ""

    def test_custom_id(self):
        doc = Document(content="Test", document_id="custom-id")
        assert doc.document_id == "custom-id"

    def test_metadata(self):
        doc = Document(content="Test", metadata={"source": "test.txt"})
        assert doc.metadata["source"] == "test.txt"


class TestDocumentLoader:
    @pytest.fixture
    def loader(self):
        return DocumentLoader()

    def test_load_text(self, loader, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("Hello world. This is a test document.")

        docs = loader.load(str(f))
        assert len(docs) == 1
        assert "Hello world" in docs[0].content
        assert docs[0].metadata["file_type"] == "txt"

    def test_load_markdown(self, loader, tmp_path):
        f = tmp_path / "test.md"
        f.write_text("# Title\n\nSome markdown content.")

        docs = loader.load(str(f))
        assert len(docs) == 1
        assert "Title" in docs[0].content
        assert docs[0].metadata["file_type"] == "markdown"

    def test_load_nonexistent_file(self, loader):
        with pytest.raises(DocumentIngestionError, match="File not found"):
            loader.load("/nonexistent/file.txt")

    def test_load_unsupported_format(self, loader, tmp_path):
        f = tmp_path / "test.xyz"
        f.write_text("content")

        with pytest.raises(DocumentIngestionError, match="Unsupported"):
            loader.load(str(f))

    def test_load_empty_text(self, loader, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("")

        with pytest.raises(DocumentIngestionError, match="empty"):
            loader.load(str(f))

    def test_load_directory(self, loader, tmp_path):
        (tmp_path / "a.txt").write_text("File A content here.")
        (tmp_path / "b.txt").write_text("File B content here.")
        (tmp_path / "c.xyz").write_text("Unsupported format.")

        docs = loader.load_directory(str(tmp_path))
        assert len(docs) == 2

    def test_load_directory_empty(self, loader, tmp_path):
        docs = loader.load_directory(str(tmp_path))
        assert len(docs) == 0

    def test_load_not_directory(self, loader):
        with pytest.raises(DocumentIngestionError, match="Not a directory"):
            loader.load_directory("/nonexistent/dir")


class TestPDFQuality:
    def test_assess_empty_pdf(self):
        report = DocumentLoader.assess_pdf_quality([], total_pages=5)
        assert report["status"] == "critical"
        assert report["extracted_pages"] == 0
        assert report["total_pages"] == 5

    def test_assess_sparse_pdf(self):
        docs = [Document(content="Hi", metadata={"page": 1})]
        report = DocumentLoader.assess_pdf_quality(docs, total_pages=1)
        assert report["status"] == "warning"
        assert report["chars_per_page"] < 100

    def test_assess_partial_pdf(self):
        docs = [Document(content="A" * 500, metadata={"page": 1})]
        report = DocumentLoader.assess_pdf_quality(docs, total_pages=3)
        assert report["status"] == "warning"
        assert report["extracted_pages"] == 1

    def test_assess_good_pdf(self):
        docs = [
            Document(content="A" * 1000, metadata={"page": 1}),
            Document(content="B" * 1000, metadata={"page": 2}),
        ]
        report = DocumentLoader.assess_pdf_quality(docs, total_pages=2)
        assert report["status"] == "ok"
        assert report["chars_per_page"] >= 500

    def test_assess_zero_pages(self):
        report = DocumentLoader.assess_pdf_quality([], total_pages=0)
        assert report["status"] == "ok"
