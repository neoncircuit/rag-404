"""The test suite must not write to the logs of the real app."""

import logging
from logging import FileHandler

from config import PROJECT_ROOT
from src.utils.logger import get_logger
from src.utils.security_logger import SecurityAuditLogger


def test_audit_events_go_to_a_temporary_file() -> None:
    """The audit log holds events of real use only."""
    audit = SecurityAuditLogger({"enabled": True})
    audit.log_ingestion_event("case.pdf", "rejected", "test")
    assert audit._log_file.is_file()
    assert not audit._log_file.is_relative_to(PROJECT_ROOT)


def test_app_log_goes_to_a_temporary_file() -> None:
    """Warnings that tests cause on purpose would look like real problems."""
    get_logger(__name__)
    files = [handler.baseFilename for handler in logging.getLogger().handlers if isinstance(handler, FileHandler)]
    assert files
    assert not any(name.startswith(str(PROJECT_ROOT)) for name in files)
