"""
Tests for the security audit logger module.
"""

import json
from pathlib import Path

from src.rag.output_validator import OutputValidationResult
from src.utils.security_logger import SecurityAuditLogger


class TestLogIngestionEvent:
    """Tests for log_ingestion_event method."""

    def test_log_ingestion_event(self, tmp_path: Path) -> None:
        """Event is written to file as valid JSON."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": True,
                },
            }
        )
        logger.log_ingestion_event(
            source="test.pdf",
            action="rejected",
            details="Injection score exceeded threshold",
            injection_score=0.85,
        )
        assert log_file.exists()
        lines = log_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 1
        event = json.loads(lines[0])
        assert event["layer"] == "ingestion"
        assert event["source"] == "test.pdf"
        assert event["action"] == "rejected"
        assert event["injection_score"] == 0.85

    def test_clean_content_not_logged(self, tmp_path: Path) -> None:
        """Accepted events are not logged when log_clean_content is False."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": False,
                },
            }
        )
        logger.log_ingestion_event(
            source="clean.pdf",
            action="accepted",
            details="Document passed validation",
            injection_score=0.0,
        )
        if log_file.exists():
            content = log_file.read_text(encoding="utf-8").strip()
            assert content == ""


class TestLogRetrievalEvent:
    """Tests for log_retrieval_event method."""

    def test_log_retrieval_event(self, tmp_path: Path) -> None:
        """Event is written with chunk counts."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": False,
                },
            }
        )
        logger.log_retrieval_event(
            query="What is HIPAA?",
            chunks_before=10,
            chunks_after=5,
            dropped_reasons=["Chunk dropped: injection score 0.6 >= 0.3"],
        )
        assert log_file.exists()
        lines = log_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 1
        event = json.loads(lines[0])
        assert event["layer"] == "retrieval"
        assert event["chunks_before"] == 10
        assert event["chunks_after"] == 5
        assert event["dropped_count"] == 5
        assert len(event["dropped_reasons"]) == 1

    def test_clean_retrieval_not_logged(self, tmp_path: Path) -> None:
        """Retrieval events with no dropped chunks are not logged when log_clean_content is False."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": False,
                },
            }
        )
        logger.log_retrieval_event(
            query="What is HIPAA?",
            chunks_before=5,
            chunks_after=5,
            dropped_reasons=[],
        )
        if log_file.exists():
            content = log_file.read_text(encoding="utf-8").strip()
            assert content == ""


class TestLogOutputEvent:
    """Tests for log_output_event method."""

    def test_log_output_event(self, tmp_path: Path) -> None:
        """Event is written with validation scores."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": False,
                },
            }
        )
        result = OutputValidationResult(
            passed=False,
            injection_influence_score=0.8,
            topic_divergence_score=0.3,
            exfiltration_risk_score=0.1,
            warnings=["High injection influence score: 0.80"],
        )
        logger.log_output_event(query="What is HIPAA?", result=result)
        assert log_file.exists()
        lines = log_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 1
        event = json.loads(lines[0])
        assert event["layer"] == "output"
        assert event["passed"] is False
        assert event["injection_influence_score"] == 0.8
        assert event["topic_divergence_score"] == 0.3
        assert event["exfiltration_risk_score"] == 0.1

    def test_clean_output_not_logged(self, tmp_path: Path) -> None:
        """Passed output events are not logged when log_clean_content is False."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                    "log_clean_content": False,
                },
            }
        )
        result = OutputValidationResult(passed=True)
        logger.log_output_event(query="What is HIPAA?", result=result)
        if log_file.exists():
            content = log_file.read_text(encoding="utf-8").strip()
            assert content == ""


class TestDisabledLogger:
    """Tests for disabled audit logging."""

    def test_disabled_no_log(self, tmp_path: Path) -> None:
        """When disabled, no log file is created."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": True,
                "audit": {
                    "enabled": False,
                    "log_file": str(log_file),
                },
            }
        )
        logger.log_ingestion_event(
            source="test.pdf",
            action="rejected",
            details="Should not appear",
            injection_score=0.9,
        )
        assert not log_file.exists()

    def test_security_disabled_no_log(self, tmp_path: Path) -> None:
        """When security itself is disabled, no log file is created."""
        log_file = tmp_path / "audit.log"
        logger = SecurityAuditLogger(
            config={
                "enabled": False,
                "audit": {
                    "enabled": True,
                    "log_file": str(log_file),
                },
            }
        )
        logger.log_ingestion_event(
            source="test.pdf",
            action="rejected",
            details="Should not appear",
            injection_score=0.9,
        )
        assert not log_file.exists()
