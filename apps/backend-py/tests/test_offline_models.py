"""
Models that are already on disk load without contacting Hugging Face.
"""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.rag.reranker import CrossEncoderReranker

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_hugging_face_usage_reporting_is_off() -> None:
    """The library asks huggingface.co for a list of AI agents once a day unless this is off."""
    code = "import config; from huggingface_hub import constants; print(constants.HF_HUB_DISABLE_TELEMETRY)"
    env = {
        name: value for name, value in os.environ.items() if name not in ("HF_HUB_DISABLE_TELEMETRY", "DO_NOT_TRACK")
    }
    reply = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_ROOT, env=env, capture_output=True, text=True)
    assert reply.stdout.strip() == "True", reply.stderr


def test_reranker_on_disk_loads_without_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """A reranker on disk is not looked up online."""
    model = Mock()
    monkeypatch.setattr("sentence_transformers.CrossEncoder", model)
    assert CrossEncoderReranker({"enabled": True}).ensure_loaded()
    assert [call.kwargs["local_files_only"] for call in model.call_args_list] == [True]


def test_missing_reranker_is_downloaded_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first use may still download the model."""
    model = Mock(side_effect=[OSError("not on disk"), Mock()])
    monkeypatch.setattr("sentence_transformers.CrossEncoder", model)
    assert CrossEncoderReranker({"enabled": True}).ensure_loaded()
    assert model.call_count == 2
    assert not model.call_args.kwargs.get("local_files_only", False)
