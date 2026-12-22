"""
Tests for optional OCR helpers and PDF OCR fallback wiring.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.handlers.error_handler import DocumentIngestionError
from src.rag.ingestion import DocumentLoader
from src.rag.ocr import (
    create_searchable_pdf,
    get_ocr_config,
    run_pdf_ocr,
    should_run_ocr,
)


class TestShouldRunOcr:
    def test_disabled_never_runs(self):
        assert should_run_ocr(enabled=False, trigger="always", quality_status="critical") is False

    def test_on_critical_only_critical(self):
        assert should_run_ocr(enabled=True, trigger="on_critical", quality_status="critical") is True
        assert should_run_ocr(enabled=True, trigger="on_critical", quality_status="warning") is False
        assert should_run_ocr(enabled=True, trigger="on_critical", quality_status="ok") is False

    def test_on_warning_includes_critical(self):
        assert should_run_ocr(enabled=True, trigger="on_warning", quality_status="critical") is True
        assert should_run_ocr(enabled=True, trigger="on_warning", quality_status="warning") is True
        assert should_run_ocr(enabled=True, trigger="on_warning", quality_status="ok") is False

    def test_always_runs_for_any_status(self):
        assert should_run_ocr(enabled=True, trigger="always", quality_status="ok") is True
        assert should_run_ocr(enabled=True, trigger="always", quality_status="warning") is True


class TestGetOcrConfig:
    def test_defaults_when_missing(self):
        cfg = get_ocr_config({})
        assert cfg["enabled"] is False
        assert cfg["backend"] == "none"
        assert cfg["trigger"] == "on_critical"
        assert cfg["language"] == "eng"

    def test_reads_nested_ingestion_ocr(self):
        cfg = get_ocr_config(
            {
                "ingestion": {
                    "ocr": {
                        "enabled": True,
                        "backend": "tesseract",
                        "trigger": "on_warning",
                        "language": "eng+fra",
                    }
                }
            }
        )
        assert cfg["enabled"] is True
        assert cfg["backend"] == "tesseract"
        assert cfg["trigger"] == "on_warning"
        assert cfg["language"] == "eng+fra"


class TestCreateSearchablePdf:
    def test_uses_injected_callable(self, tmp_path):
        source = tmp_path / "in.pdf"
        source.write_bytes(b"%PDF-1.4")

        def fake_ocr(inp: str, out: str, **kwargs) -> None:
            Path(out).write_bytes(b"%PDF-OCR")
            assert kwargs.get("force_ocr") is True
            assert kwargs.get("language") == "eng"

        out_path = create_searchable_pdf(str(source), language="eng", ocr_callable=fake_ocr)
        try:
            assert Path(out_path).exists()
            assert Path(out_path).read_bytes() == b"%PDF-OCR"
        finally:
            Path(out_path).unlink(missing_ok=True)

    def test_missing_ocrmypdf_raises_with_hint(self, tmp_path):
        source = tmp_path / "in.pdf"
        source.write_bytes(b"%PDF-1.4")

        with (
            patch(
                "src.rag.ocr.importlib.import_module",
                side_effect=ImportError("No module named ocrmypdf"),
            ),
            pytest.raises(DocumentIngestionError, match="requirements-ocr"),
        ):
            create_searchable_pdf(str(source), ocr_callable=None)


class TestRunPdfOcr:
    def test_unlimited_ocr_not_implemented(self, tmp_path):
        source = tmp_path / "in.pdf"
        source.write_bytes(b"%PDF-1.4")
        with pytest.raises(DocumentIngestionError, match="not implemented"):
            run_pdf_ocr(str(source), backend="unlimited_ocr")

    def test_none_backend_rejected(self, tmp_path):
        source = tmp_path / "in.pdf"
        source.write_bytes(b"%PDF-1.4")
        with pytest.raises(DocumentIngestionError, match="not available"):
            run_pdf_ocr(str(source), backend="none")

    def test_tesseract_delegates_to_create(self, tmp_path):
        source = tmp_path / "in.pdf"
        source.write_bytes(b"%PDF-1.4")
        fake = MagicMock(return_value=str(tmp_path / "out.pdf"))
        with patch("src.rag.ocr.create_searchable_pdf", fake):
            result = run_pdf_ocr(str(source), backend="tesseract", language="eng")
        assert result == str(tmp_path / "out.pdf")
        fake.assert_called_once()


class TestLoadPdfOcrWiring:
    def test_default_path_skips_ocr_when_disabled(self, tmp_path):
        pdf_path = str(tmp_path / "doc.pdf")
        Path(pdf_path).write_bytes(b"%PDF-1.4")
        loader = DocumentLoader(ocr_config={"enabled": False, "backend": "tesseract", "trigger": "always"})

        with (
            patch(
                "src.rag.ingestion.extract_pages_from_pdf",
                return_value=([("Hello page", 1)], 1),
            ),
            patch("src.rag.ingestion.run_pdf_ocr") as mock_ocr,
        ):
            docs = loader.load_pdf(pdf_path)

        assert len(docs) == 1
        assert docs[0].content == "Hello page"
        assert "ocr_backend" not in docs[0].metadata
        mock_ocr.assert_not_called()

    def test_ocr_runs_on_critical_when_enabled(self, tmp_path):
        pdf_path = str(tmp_path / "scanned.pdf")
        Path(pdf_path).write_bytes(b"%PDF-1.4")
        searchable = tmp_path / "searchable.pdf"
        searchable.write_bytes(b"%PDF-OCR")

        loader = DocumentLoader(
            ocr_config={
                "enabled": True,
                "backend": "tesseract",
                "trigger": "on_critical",
                "language": "eng",
            }
        )

        with (
            patch(
                "src.rag.ingestion.extract_pages_from_pdf",
                side_effect=[
                    ([], 2),  # initial pypdf: empty
                    ([("OCR recovered text", 1), ("More text", 2)], 2),
                ],
            ),
            patch("src.rag.ingestion.run_pdf_ocr", return_value=str(searchable)) as mock_ocr,
            patch("src.rag.ingestion.cleanup_temp_pdf") as mock_cleanup,
        ):
            docs = loader.load_pdf(pdf_path)

        mock_ocr.assert_called_once()
        mock_cleanup.assert_called_once_with(str(searchable))
        assert len(docs) == 2
        assert docs[0].metadata["source"] == pdf_path
        assert docs[0].metadata["page"] == 1
        assert docs[0].metadata["ocr_backend"] == "tesseract"
        assert docs[1].metadata["page"] == 2

    def test_ocr_skipped_on_warning_when_trigger_is_critical(self, tmp_path):
        pdf_path = str(tmp_path / "sparse.pdf")
        Path(pdf_path).write_bytes(b"%PDF-1.4")
        loader = DocumentLoader(
            ocr_config={
                "enabled": True,
                "backend": "tesseract",
                "trigger": "on_critical",
            }
        )

        with (
            patch(
                "src.rag.ingestion.extract_pages_from_pdf",
                return_value=([("Hi", 1)], 1),  # sparse -> warning
            ),
            patch("src.rag.ingestion.run_pdf_ocr") as mock_ocr,
        ):
            docs = loader.load_pdf(pdf_path)

        assert len(docs) == 1
        mock_ocr.assert_not_called()

    def test_quality_message_mentions_ocr_docs(self):
        report = DocumentLoader.assess_pdf_quality([], total_pages=3)
        assert report["status"] == "critical"
        assert "setup_guide.md" in report["message"]
